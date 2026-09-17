"""
01_download_data.py
-------------------
Builds the raw corpus: Spotify daily Top 200 charts for ~75 countries,
sampled monthly from January 2018 to the present.

WHY THIS SOURCE
  Spotify retired its public charts download in 2021 and its current charts
  site needs a logged-in session, so there is no longer a free, direct feed of
  historical country charts. kworb.net has published the daily Top 200 for
  every Spotify chart country since 2017, and the Internet Archive has been
  crawling those pages the whole time. Reading kworb's pages back out of the
  Wayback Machine therefore reconstructs the daily charts as they stood on
  each date - free, public, no login, no API key, and independently verifiable
  by anyone who opens the same archived URL.

HOW IT WORKS
  1. Read kworb's country index to get the list of chart countries.
  2. For each country, ask the Wayback timemap index for every successful
     capture of that country's daily chart page, collapsed to one per month.
  3. Download each capture with the "id_" modifier, which returns the original
     page bytes without the Archive's navigation banner injected.
  4. Save gzipped to data/raw/<country>/<timestamp>.html.gz and record the
     capture in data/raw/manifest.csv.

  The script is resumable: captures already on disk are skipped, so it can be
  stopped and restarted without re-downloading anything.

Run:  python3 scripts/01_download_data.py
No third-party libraries required. Expect roughly an hour on a first run.
"""

import concurrent.futures
import csv
import gzip
import http.client
import json
import os
import re
import sys
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(HERE, "..", "data", "raw")
MANIFEST = os.path.join(RAW_DIR, "manifest.csv")
IDX_DIR = os.path.join(RAW_DIR, "_cdx")

INDEX_URL = "https://kworb.net/spotify/"
PAGE_URL = "https://kworb.net/spotify/country/{cc}_daily.html"
INDEX_PATH = (
    "/web/timemap/json"
    "?url=kworb.net/spotify/country/{cc}_daily.html&matchType=exact"
    "&output=json&fl=timestamp&filter=statuscode:200"
    "&from={start}&to={end}&collapse=timestamp:6&limit=400"
)
SNAPSHOT_PATH = "/web/{ts}id_/https://kworb.net/spotify/country/{cc}_daily.html"

START = "20180101"          # Spotify's country charts are thin before 2018
END = "20261231"
WORKERS = 3                 # concurrent page downloads; above this throughput falls
RETRIES = 12                # refusals are instant, so retry often and briefly
TIMEOUT = 90
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) global-repertoire-shift/1.0"

ARCHIVE_HOST = "web.archive.org"

# One keep-alive connection per worker thread.
#
# Opening a fresh TLS connection per page was the thing that made this step
# fail: a few hundred short-lived connections in a row and the Archive starts
# refusing new ones outright, which arrives as an instant "connection refused"
# rather than an HTTP error. Holding one connection per thread and reusing it
# takes the download from roughly 0.3 pages a second, most of them failing, to
# a steady 1.3 a second with no failures at all.
_local = threading.local()


def _connection():
    connection = getattr(_local, "connection", None)
    if connection is None:
        connection = http.client.HTTPSConnection(ARCHIVE_HOST, timeout=TIMEOUT)
        _local.connection = connection
    return connection


def _drop_connection():
    try:
        _local.connection.close()
    except Exception:                                      # noqa: BLE001
        pass
    _local.connection = None


def archive_get(path, tries=RETRIES, label=""):
    """
    GET a path on web.archive.org over this thread's kept-alive connection.

    A refused connection costs a tenth of a second, so it is worth retrying
    many times with a short backoff rather than a few times with a long one.
    """
    delay = 0.4
    for attempt in range(tries):
        try:
            connection = _connection()
            connection.request("GET", path, headers={
                "User-Agent": UA,
                "Accept-Encoding": "identity",
            })
            response = connection.getresponse()
            body = response.read()
            if response.status == 200:
                return body
            if response.status in (429, 502, 503, 504):
                time.sleep(delay)
                delay = min(delay * 1.6, 10)
                continue
            return None                                    # 404 and friends: real answers
        except Exception:                                  # noqa: BLE001
            _drop_connection()
            time.sleep(delay)
            delay = min(delay * 1.5, 8)
    if label:
        print(f"    give up {label}", flush=True)
    return None


def fetch(url, timeout=TIMEOUT):
    """Plain one-off GET, used only for kworb's country index."""
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def country_codes():
    """Chart countries, read from kworb's own index so the list stays current."""
    html = fetch(INDEX_URL, timeout=60).decode("utf-8", "replace")
    codes = sorted(set(re.findall(r"country/([a-z]{2}|global)_daily\.html", html)))
    return codes


def captures(cc):
    """
    One archived capture per month for this country's daily chart page.

    Uses the Wayback "timemap" index rather than the older CDX search endpoint:
    both return the same captures, but CDX answers these queries with a 504
    under load while timemap returns in about a second. Each country's capture
    list is cached on disk so a rerun never re-queries the index.
    """
    cache = os.path.join(IDX_DIR, f"{cc}.json")
    if os.path.exists(cache):
        with open(cache, encoding="utf-8") as f:
            return json.load(f)

    url = INDEX_PATH.format(cc=cc, start=START, end=END)
    raw = archive_get(url, tries=6, label=f"index {cc}")
    if raw is None:
        return []
    try:
        rows = json.loads(raw.decode("utf-8", "replace"))
    except json.JSONDecodeError:
        return []
    stamps = [r[0] for r in rows[1:]]
    with open(cache, "w", encoding="utf-8") as f:
        json.dump(stamps, f)
    return stamps


def download_capture(task):
    """Download one archived capture. Returns a manifest row, or None."""
    cc, ts = task
    out_dir = os.path.join(RAW_DIR, cc)
    path = os.path.join(out_dir, f"{ts}.html.gz")
    if os.path.exists(path) and os.path.getsize(path) > 5000:
        return (cc, ts, os.path.getsize(path))

    body = archive_get(SNAPSHOT_PATH.format(ts=ts, cc=cc), label=f"{cc} {ts}")
    # A real Top 200 page is ~70 KB; anything much smaller is an error page.
    if body is None or len(body) < 20000:
        return None

    with gzip.open(path, "wb") as f:
        f.write(body)
    return (cc, ts, os.path.getsize(path))


def main():
    os.makedirs(RAW_DIR, exist_ok=True)
    os.makedirs(IDX_DIR, exist_ok=True)
    codes = country_codes()
    print(f"kworb lists {len(codes)} Spotify chart countries with a daily page.")
    print(f"Sampling one archived capture per month, {START[:4]} to date.\n")

    # Phase 1: build the capture list for every country, one country at a time.
    # The index endpoint throttles hard under concurrency, and a throttled
    # country silently becomes a country with no data, so this phase is serial
    # and cached to disk.
    print("Indexing archived captures...")
    plan = {}
    for cc in codes:
        plan[cc] = captures(cc)
        print(f"  {cc:<7} {len(plan[cc]):>3} monthly captures", flush=True)
    total = sum(len(v) for v in plan.values())
    print(f"\n{total:,} captures to fetch across "
          f"{sum(1 for v in plan.values() if v)} countries.\n")

    # Phase 2: fetch the pages themselves. Work is queued capture by capture
    # rather than country by country, so a country with 20 captures does not
    # leave a worker idle while a country with 76 is still going.
    tasks = [(cc, ts) for cc in codes for ts in plan[cc]]
    for cc in codes:
        os.makedirs(os.path.join(RAW_DIR, cc), exist_ok=True)

    all_rows, done, failed = [], 0, 0
    started = time.time()
    with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
        for row in pool.map(download_capture, tasks):
            done += 1
            if row is None:
                failed += 1
            else:
                all_rows.append(row)
            if done % 100 == 0:
                rate = done / max(time.time() - started, 1)
                left = (len(tasks) - done) / max(rate, 0.01) / 60
                print(f"  {done:,}/{len(tasks):,}  {rate:.1f}/s  "
                      f"~{left:.0f} min left  failed={failed}", flush=True)

    all_rows.sort()
    with open(MANIFEST, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["country_code", "wayback_timestamp", "bytes_gzipped"])
        w.writerows(all_rows)

    countries = len({r[0] for r in all_rows})
    mb = sum(r[2] for r in all_rows) / (1024 * 1024)
    print(f"\n{len(all_rows):,} captures across {countries} countries ({mb:.0f} MB gzipped)")
    print(f"manifest: {os.path.normpath(MANIFEST)}")
    print("\nDone. Next step:  python3 scripts/02_clean_data.py")


if __name__ == "__main__":
    sys.exit(main())
