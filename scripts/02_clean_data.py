"""
02_clean_data.py
----------------
Parses the saved country chart pages into one tidy table:
one row per (country, chart position).

WHY THE TRACK ID MATTERS
Each chart row links to a Spotify track ID. That ID is the join key used to
tell whether a song charting in Taiwan is the same song charting in Brazil.
Matching on title text would fail across scripts, translations, remixes and
punctuation; the ID does not.

CLEANING DECISIONS
  1. Country name is taken from each page's <title> ("Spotify Daily Chart -
     Taiwan"), so names come from the source rather than a hand-typed map.
  2. Artist and title are read from their <a> tags, not by splitting on " - ",
     because titles themselves contain " - " (e.g. "甲乙丙丁 - 你我怎么两清").
  3. Featured artists in "(w/ ...)" are counted but kept out of primary_artist.
  4. Numbers are stripped of thousands separators; "-" and blanks become empty.
  5. Rows missing a track ID are dropped - they cannot be joined across
     countries, which is the whole point of the analysis.

Run:  python3 scripts/02_clean_data.py
No third-party libraries required.
"""

import csv
import html
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "..", "data", "raw")
OUT = os.path.join(HERE, "..", "data", "processed", "chart_rows.csv")
LOG = os.path.join(HERE, "..", "data", "processed", "cleaning_log.txt")

ROW_RE = re.compile(r"<tr>(.*?)</tr>", re.S)
CELL_RE = re.compile(r"<t[dh][^>]*>(.*?)</t[dh]>", re.S)
ARTIST_RE = re.compile(r'href="\.\./artist/([A-Za-z0-9]+)\.html">(.*?)</a>', re.S)
TRACK_RE = re.compile(r'href="\.\./track/([A-Za-z0-9]+)\.html">(.*?)</a>', re.S)
TITLE_RE = re.compile(r"<title>\s*Spotify Daily Chart\s*-\s*(.*?)\s*</title>", re.S | re.I)


def text(s):
    """Strip tags, unescape entities, collapse whitespace."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s))).strip()


def number(s):
    """'75,848' -> 75848 ; '-' or '' -> None."""
    s = text(s).replace(",", "").replace("+", "")
    if s in ("", "-", "--"):
        return None
    try:
        return int(s)
    except ValueError:
        return None


def main():
    files = sorted(f for f in os.listdir(RAW) if f.endswith("_daily.html"))
    if not files:
        sys.exit("No chart pages found. Run: python3 scripts/01_fetch_charts.py")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out_rows = []
    stats = {"files": 0, "rows_seen": 0, "no_track_id": 0, "unparsed": 0}

    for fname in files:
        code = fname.replace("_daily.html", "")
        with open(os.path.join(RAW, fname), encoding="utf-8", errors="ignore") as f:
            page = f.read()

        m = TITLE_RE.search(page)
        country = text(m.group(1)) if m else code.upper()
        table = re.search(r"<table.*?</table>", page, re.S)
        if not table:
            stats["unparsed"] += 1
            continue
        stats["files"] += 1

        for raw_row in ROW_RE.findall(table.group(0)):
            cells = CELL_RE.findall(raw_row)
            if len(cells) < 11 or text(cells[0]) in ("Pos", ""):
                continue
            stats["rows_seen"] += 1

            artists = ARTIST_RE.findall(cells[2])
            track = TRACK_RE.search(cells[2])
            if not track or not artists:
                stats["no_track_id"] += 1
                continue

            rank = number(cells[0])
            if rank is None:
                continue

            out_rows.append({
                "country_code": code,
                "country": country,
                "is_global_chart": 1 if code == "global" else 0,
                "rank": rank,
                "track_id": track.group(1),
                "title": text(track.group(2)),
                "artist_id": artists[0][0],
                "primary_artist": text(artists[0][1]),
                "n_credited_artists": len(artists),
                "is_collaboration": 1 if len(artists) > 1 else 0,
                "days_on_chart": number(cells[3]),
                "peak_position": number(cells[4]),
                "days_at_peak": number(re.sub(r"[()x]", "", text(cells[5]))),
                "streams": number(cells[6]),
                "streams_change": number(cells[7]),
                "streams_7day": number(cells[8]),
                "streams_total": number(cells[10]),
            })

    if not out_rows:
        sys.exit("Parsed no rows - the source page layout may have changed.")

    out_rows.sort(key=lambda r: (r["is_global_chart"], r["country"], r["rank"]))
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)

    countries = {r["country"] for r in out_rows if not r["is_global_chart"]}
    report = [
        "SPOTIFY COUNTRY CHARTS - CLEANING LOG",
        "=" * 46,
        f"Chart pages parsed        : {stats['files']}",
        f"Table rows seen           : {stats['rows_seen']:,}",
        f"Dropped - no track ID     : {stats['no_track_id']:,}",
        f"Pages unparsed            : {stats['unparsed']}",
        f"Rows written              : {len(out_rows):,}",
        f"Countries                 : {len(countries)}",
        f"Distinct tracks           : {len({r['track_id'] for r in out_rows}):,}",
        f"Distinct artists          : {len({r['artist_id'] for r in out_rows}):,}",
    ]
    txt = "\n".join(report)
    with open(LOG, "w", encoding="utf-8") as f:
        f.write(txt + "\n")
    print(txt)
    print(f"\nClean file: {os.path.normpath(OUT)}")
    print("Next step:  python3 scripts/03_build_metrics.py")


if __name__ == "__main__":
    main()
