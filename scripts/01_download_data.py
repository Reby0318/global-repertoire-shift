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
  2. For each country, ask the Wayback CDX API for every successful capture of
     that country's daily chart page, collapsed to one capture per month.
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
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(HERE, "..", "data", "raw")
MANIFEST = os.path.join(RAW_DIR, "manifest.csv")

INDEX_URL = "https://kworb.net/spotify/"
PAGE_URL = "https://kworb.net/spotify/country/{cc}_daily.html"
CDX_URL = (
    "http://web.archive.org/cdx/search/cdx"
    "?url=kworb.net/spotify/country/{cc}_daily.html"
    "&output=json&fl=timestamp&filter=statuscode:200"
    "&from={start}&to={end}&collapse=timestamp:6&limit=400"
)
SNAPSHOT_URL = "https://web.archive.org/web/{ts}id_/https://kworb.net/spotify/country/{cc}_daily.html"

START = "20180101"          # Spotify's country charts are thin before 2018
END = "20261231"
WORKERS = 5                 # deliberately gentle on the Internet Archive
RETRIES = 5
UA = "global-repertoire-shift/1.0 (academic chart research; contact via GitHub)"

CTX = ssl.create_default_context()


def fetch(url, timeout=120):
    """GET a URL with a browser-ish user agent, returning bytes."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read()


def fetch_with_retry(url, timeout=120, tries=RETRIES, label=""):
    """
    The Wayback Machine routinely returns 429/503 or simply hangs under load.
    Back off and try again rather than dropping the capture, because a missing
    month silently biases the trend lines this project is built on.
    """
    delay = 3.0
    for attempt in range(1, tries + 1):
        try:
            return fetch(url, timeout=timeout)
        except Exception as exc:                       # noqa: BLE001 - any network fault
            if attempt == tries:
                print(f"    give up {label}: {type(exc).__name__}")
                return None
            time.sleep(delay)
            delay = min(delay * 2, 60)
    return None


def country_codes():
    """Chart countries, read from kworb's own index so the list stays current."""
    html = fetch(INDEX_URL, timeout=60).decode("utf-8", "replace")
    codes = sorted(set(re.findall(r"country/([a-z]{2}|global)_daily\.html", html)))
    return codes


def captures(cc):
    """One archived capture per month for this country's daily chart page."""
    url = CDX_URL.format(cc=cc, start=START, end=END)
    raw = fetch_with_retry(url, timeout=180, label=f"cdx {cc}")
    if raw is None:
        return []
    try:
        rows = json.loads(raw.decode("utf-8", "replace"))
    except json.JSONDecodeError:
        return []
    return [r[0] for r in rows[1:]]


def download_country(cc):
    """Download every monthly capture for one country. Returns manifest rows."""
    out_dir = os.path.join(RAW_DIR, cc)
    os.makedirs(out_dir, exist_ok=True)
    rows, got, skipped, failed = [], 0, 0, 0

    for ts in captures(cc):
        path = os.path.join(out_dir, f"{ts}.html.gz")
        if os.path.exists(path) and os.path.getsize(path) > 5000:
            rows.append((cc, ts, os.path.getsize(path)))
            skipped += 1
            continue

        body = fetch_with_retry(
            SNAPSHOT_URL.format(ts=ts, cc=cc), timeout=120, label=f"{cc} {ts}"
        )
        # A real chart page is ~70 KB; anything tiny is an error page.
        if body is None or len(body) < 20000:
            failed += 1
            continue

        with gzip.open(path, "wb") as f:
            f.write(body)
        rows.append((cc, ts, os.path.getsize(path)))
        got += 1
        time.sleep(0.4)

    print(f"  {cc:<7} captures={len(rows):>3}  new={got:<4} cached={skipped:<4} failed={failed}",
          flush=True)
    return rows


def main():
    os.makedirs(RAW_DIR, exist_ok=True)
    codes = country_codes()
    print(f"kworb lists {len(codes)} Spotify chart countries with a daily page.")
    print(f"Sampling one archived capture per month, {START[:4]} to date.\n")

    all_rows = []
    with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
        for rows in pool.map(download_country, codes):
            all_rows.extend(rows)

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
