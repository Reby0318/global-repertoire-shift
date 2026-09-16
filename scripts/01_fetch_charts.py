"""
01_fetch_charts.py
------------------
Downloads the current Spotify daily chart for every available country from
kworb.net, which mirrors Spotify's public country charts.

Source : https://kworb.net/spotify/
Why    : Spotify retired its own public charts download, and its charts site
         now requires a login. kworb publishes the same daily country charts
         as plain HTML, is free, needs no account, and its robots.txt allows
         crawling ("User-agent: * / Allow: /").

Politeness: one request at a time with a delay between them, and pages are
cached on disk so re-runs do not re-download anything.

Run:  python3 scripts/01_fetch_charts.py
No third-party libraries required.
"""

import os
import re
import sys
import time
import urllib.error
import urllib.request

BASE = "https://kworb.net/spotify/"
INDEX = BASE
DELAY_SECONDS = 0.8          # be a considerate guest on someone else's server
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "..", "data", "raw")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="ignore")


def cached(name, url):
    """Fetch url unless we already have it on disk. Returns the HTML."""
    path = os.path.join(RAW, name)
    if os.path.exists(path) and os.path.getsize(path) > 2000:
        with open(path, encoding="utf-8") as f:
            return f.read(), False
    html = get(url)
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return html, True


def main():
    os.makedirs(RAW, exist_ok=True)

    print("Finding available country charts...")
    index, _ = cached("_index.html", INDEX)
    codes = sorted(set(re.findall(r'href="country/([a-z]{2})_daily\.html"', index)))
    if not codes:
        sys.exit("No country links found - the source page layout may have changed.")
    targets = [("global", "country/global_daily.html")] + \
              [(c, f"country/{c}_daily.html") for c in codes]
    print(f"  {len(targets)} charts to collect (1 global + {len(codes)} countries)\n")

    fetched = skipped = failed = 0
    for i, (code, path) in enumerate(targets, 1):
        try:
            _, was_new = cached(f"{code}_daily.html", BASE + path)
            if was_new:
                fetched += 1
                time.sleep(DELAY_SECONDS)
            else:
                skipped += 1
            status = "downloaded" if was_new else "cached"
        except (urllib.error.URLError, urllib.error.HTTPError) as e:
            failed += 1
            status = f"FAILED ({e})"
        print(f"  [{i:>2}/{len(targets)}] {code:<7} {status}")

    print(f"\nDownloaded {fetched}, already cached {skipped}, failed {failed}.")
    print(f"Saved to {os.path.normpath(RAW)}")
    print("\nNext step:  python3 scripts/02_clean_data.py")


if __name__ == "__main__":
    main()
