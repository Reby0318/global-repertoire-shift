"""
02_clean_data.py
----------------
Parses the archived chart pages into one tidy table: one row per chart slot
(country x chart date x rank).

CLEANING DECISIONS (all documented in data/DATA_DICTIONARY.md):
  1. Columns are located by their header text, not by position. kworb added a
     rolling "7Day" column partway through the period, so a fixed column index
     silently reads streams out of the wrong cell on older captures.
  2. The chart date is taken from the page's own title, not from the Wayback
     capture timestamp. The Archive's crawl time can be hours or days after
     the chart it captured, and the page states the real chart date.
  3. Short charts are KEPT, not dropped. Spotify only lists tracks above a
     stream floor, so a small market's "Top 200" genuinely held 53 entries in
     2019 and fills out as the market grows. Discarding those would drop the
     early years of exactly the markets this project is about. Captures with
     fewer than 50 rows are dropped as broken; chart depth is carried through
     as a column so a deepening chart can never be mistaken for a repertoire
     shift.
  4. Where more than one capture exists for the same country and chart date,
     the later capture wins - kworb backfills streams, so the later copy of a
     given day's chart is the more complete one.
  5. Artist credits are kept as Spotify artist IDs, so acts are matched by
     identity rather than by a spelling of their name. The lead artist is the
     first credit; "(w/ ...)" names are counted but not treated as lead.
  6. Rank must be 1-200 and streams must be non-negative; rows failing either
     check are dropped and counted in the cleaning log.
  7. The "global" chart is parsed and kept, but flagged, because it is an
     aggregate of the others and must never be treated as a 76th market.

Run:  python3 scripts/02_clean_data.py
No third-party libraries required.
"""

import csv
import glob
import gzip
import html
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.path.join(HERE, "..", "data", "raw")
OUT_DIR = os.path.join(HERE, "..", "data", "processed")
OUT = os.path.join(OUT_DIR, "chart_slots.csv")
LOG = os.path.join(OUT_DIR, "cleaning_log.txt")
MARKETS = os.path.join(OUT_DIR, "markets.csv")

MIN_ROWS = 50           # below this the capture is broken, not merely a short chart
MAX_RANK = 200

ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S)
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.S)
TH_RE = re.compile(r"<th[^>]*>(.*?)</th>", re.S)
THEAD_RE = re.compile(r"<thead[^>]*>(.*?)</thead>", re.S)
ARTIST_RE = re.compile(r'href="\.\./artist/([^"]+)\.html">(.*?)</a>')
TRACK_RE = re.compile(r'href="\.\./track/([^"]+)\.html">(.*?)</a>')
TITLE_RE = re.compile(r'<span class="pagetitle">(?:<strong>)?\s*([^<|]+)')
DATE_RE = re.compile(r"(\d{4})/(\d{2})/(\d{2})")

# Country name and reporting region for every Spotify chart market.
# Regions follow IFPI's Global Music Report groupings, which is what the
# industry growth figures this project is framed against are reported in.
# Turkiye sits in Europe there, not in MENA, and is placed the same way here.
MARKET_INFO = {
    "ae": ("United Arab Emirates", "Middle East & North Africa"),
    "ar": ("Argentina", "Latin America"),
    "at": ("Austria", "Europe"),
    "au": ("Australia", "Australasia"),
    "be": ("Belgium", "Europe"),
    "bg": ("Bulgaria", "Europe"),
    "bo": ("Bolivia", "Latin America"),
    "br": ("Brazil", "Latin America"),
    "by": ("Belarus", "Europe"),
    "ca": ("Canada", "USA & Canada"),
    "ch": ("Switzerland", "Europe"),
    "cl": ("Chile", "Latin America"),
    "co": ("Colombia", "Latin America"),
    "cr": ("Costa Rica", "Latin America"),
    "cy": ("Cyprus", "Europe"),
    "cz": ("Czechia", "Europe"),
    "de": ("Germany", "Europe"),
    "dk": ("Denmark", "Europe"),
    "do": ("Dominican Republic", "Latin America"),
    "ec": ("Ecuador", "Latin America"),
    "ee": ("Estonia", "Europe"),
    "eg": ("Egypt", "Middle East & North Africa"),
    "es": ("Spain", "Europe"),
    "fi": ("Finland", "Europe"),
    "fr": ("France", "Europe"),
    "gb": ("United Kingdom", "Europe"),
    "gr": ("Greece", "Europe"),
    "gt": ("Guatemala", "Latin America"),
    "hk": ("Hong Kong", "Asia"),
    "hn": ("Honduras", "Latin America"),
    "hu": ("Hungary", "Europe"),
    "id": ("Indonesia", "Asia"),
    "ie": ("Ireland", "Europe"),
    "il": ("Israel", "Middle East & North Africa"),
    "in": ("India", "Asia"),
    "is": ("Iceland", "Europe"),
    "it": ("Italy", "Europe"),
    "jp": ("Japan", "Asia"),
    "kr": ("South Korea", "Asia"),
    "kz": ("Kazakhstan", "Asia"),
    "lt": ("Lithuania", "Europe"),
    "lu": ("Luxembourg", "Europe"),
    "lv": ("Latvia", "Europe"),
    "ma": ("Morocco", "Middle East & North Africa"),
    "mt": ("Malta", "Europe"),
    "mx": ("Mexico", "Latin America"),
    "my": ("Malaysia", "Asia"),
    "ng": ("Nigeria", "Sub-Saharan Africa"),
    "ni": ("Nicaragua", "Latin America"),
    "nl": ("Netherlands", "Europe"),
    "no": ("Norway", "Europe"),
    "nz": ("New Zealand", "Australasia"),
    "pa": ("Panama", "Latin America"),
    "pe": ("Peru", "Latin America"),
    "ph": ("Philippines", "Asia"),
    "pk": ("Pakistan", "Asia"),
    "pl": ("Poland", "Europe"),
    "pt": ("Portugal", "Europe"),
    "py": ("Paraguay", "Latin America"),
    "ro": ("Romania", "Europe"),
    "ru": ("Russia", "Europe"),
    "sa": ("Saudi Arabia", "Middle East & North Africa"),
    "se": ("Sweden", "Europe"),
    "sg": ("Singapore", "Asia"),
    "sk": ("Slovakia", "Europe"),
    "sv": ("El Salvador", "Latin America"),
    "th": ("Thailand", "Asia"),
    "tr": ("Turkiye", "Europe"),
    "tw": ("Taiwan", "Asia"),
    "ua": ("Ukraine", "Europe"),
    "us": ("United States", "USA & Canada"),
    "uy": ("Uruguay", "Latin America"),
    "ve": ("Venezuela", "Latin America"),
    "vn": ("Vietnam", "Asia"),
    "za": ("South Africa", "Sub-Saharan Africa"),
    "global": ("Global (aggregate)", "Aggregate"),
}

# Markets whose charts are sung in a language they share with a larger market.
# A track made in Austria often peaks in Germany, and a track made in Uruguay
# often peaks in Argentina, so a "strongest market" origin rule will book it to
# the larger neighbour. These pairs are carried through to the KPI step so the
# bias can be measured rather than assumed away. Recorded in the paper.
LANGUAGE_BLOC = {
    "Spanish": ["ar", "bo", "cl", "co", "cr", "do", "ec", "es", "gt", "hn",
                "mx", "ni", "pa", "pe", "py", "sv", "uy", "ve"],
    "Portuguese": ["br", "pt"],
    "English": ["au", "ca", "gb", "ie", "nz", "us", "za"],
    "German": ["at", "ch", "de"],
    "French": ["be", "ch", "fr", "lu"],
    "Arabic": ["ae", "eg", "ma", "sa"],
    "Russian": ["by", "kz", "ru"],
    "Dutch": ["be", "nl"],
}


def strip_tags(fragment):
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def to_int(fragment):
    text = strip_tags(fragment).replace(",", "").replace("+", "").replace("−", "-")
    if text in ("", "-", "="):
        return None
    try:
        return int(text)
    except ValueError:
        return None


def column_index(page):
    """
    Map the table's header labels to column positions.

    kworb's daily pages carried 9 columns until 2023 and 11 afterwards, when a
    rolling 7-day pair was inserted between "Streams+" and "Total". Reading the
    header keeps streams and totals correct on both layouts.
    """
    head = THEAD_RE.search(page)
    if not head:
        return None
    labels = [strip_tags(h).lower() for h in TH_RE.findall(head.group(1))]
    index = {}
    for position, label in enumerate(labels):
        if label in ("pos",) and "rank" not in index:
            index["rank"] = position
        elif label in ("days", "wks", "weeks"):
            index["days_on_chart"] = position
        elif label == "pk":
            index["peak"] = position
        elif label == "streams" and "streams" not in index:
            index["streams"] = position
        elif label == "total":
            index["total_streams"] = position
    return index if {"rank", "streams"} <= set(index) else None


def parse_page(page):
    """Return (chart_date, [slot dicts]) for one archived chart page."""
    title = TITLE_RE.search(page)
    date_match = DATE_RE.search(title.group(1)) if title else None
    chart_date = "-".join(date_match.groups()) if date_match else None

    index = column_index(page)
    if index is None:
        return chart_date, []

    slots = []
    for row in ROW_RE.findall(page):
        cells = TD_RE.findall(row)
        if len(cells) <= index["streams"]:
            continue
        rank = to_int(cells[index["rank"]])
        if rank is None:
            continue

        credit = cells[2] if len(cells) > 2 else ""
        artists = ARTIST_RE.findall(credit)
        track = TRACK_RE.search(credit)
        if not artists or not track:
            continue

        slots.append({
            "rank": rank,
            "track_id": track.group(1),
            "title": strip_tags(track.group(2)),
            "artist_id": artists[0][0],
            "artist": strip_tags(artists[0][1]),
            "n_credited_artists": len(artists),
            "days_on_chart": to_int(cells[index["days_on_chart"]])
                             if "days_on_chart" in index else None,
            "peak_rank": to_int(cells[index["peak"]]) if "peak" in index else None,
            "streams": to_int(cells[index["streams"]]),
            "total_streams": to_int(cells[index["total_streams"]])
                             if "total_streams" in index and
                                len(cells) > index["total_streams"] else None,
        })
    return chart_date, slots


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    files = sorted(glob.glob(os.path.join(RAW_DIR, "*", "*.html.gz")))
    if not files:
        sys.exit("No raw captures found. Run scripts/01_download_data.py first.")

    print(f"Parsing {len(files):,} archived chart captures...")

    # keyed on (country, chart_date) so a rerun of the same chart day collapses
    best = {}
    dropped = Counter()
    undated = 0

    for n, path in enumerate(files, 1):
        country = os.path.basename(os.path.dirname(path))
        capture = os.path.basename(path).split(".")[0]
        with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
            page = f.read()

        chart_date, slots = parse_page(page)
        if chart_date is None:
            # Fall back to the capture date; counted and reported.
            chart_date = f"{capture[:4]}-{capture[4:6]}-{capture[6:8]}"
            undated += 1
        if len(slots) < MIN_ROWS:
            dropped["capture with under 50 rows"] += 1
            continue

        key = (country, chart_date)
        if key not in best or capture > best[key][0]:
            best[key] = (capture, slots)

        if n % 500 == 0:
            print(f"  {n:,}/{len(files):,}", flush=True)

    print(f"  {len(best):,} distinct country-days kept "
          f"({len(files) - len(best) - sum(dropped.values()):,} duplicate captures collapsed)")

    rows_written = 0
    per_country = Counter()
    per_month = Counter()
    depth_bands = Counter()
    for _key, (_capture, slots) in best.items():
        n = len(slots)
        band = ("200 (full)" if n >= 200 else "150-199" if n >= 150
                else "100-149" if n >= 100 else "50-99")
        depth_bands[band] += 1

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "country_code", "market", "region", "is_aggregate",
            "chart_date", "chart_month", "chart_depth", "rank", "track_id", "track_title",
            "artist_id", "artist", "n_credited_artists",
            "days_on_chart", "peak_rank", "streams", "total_streams",
        ])
        for (country, chart_date), (_capture, slots) in sorted(best.items()):
            market, region = MARKET_INFO.get(country, (country.upper(), "Unknown"))
            is_aggregate = 1 if country == "global" else 0
            chart_depth = len(slots)
            for slot in slots:
                if not 1 <= slot["rank"] <= MAX_RANK:
                    dropped["rank out of range"] += 1
                    continue
                if slot["streams"] is None or slot["streams"] < 0:
                    dropped["missing or negative streams"] += 1
                    continue
                writer.writerow([
                    country, market, region, is_aggregate,
                    chart_date, chart_date[:7], chart_depth, slot["rank"],
                    slot["track_id"], slot["title"],
                    slot["artist_id"], slot["artist"], slot["n_credited_artists"],
                    slot["days_on_chart"], slot["peak_rank"],
                    slot["streams"], slot["total_streams"],
                ])
                rows_written += 1
                per_country[country] += 1
                per_month[chart_date[:7]] += 1

    with open(MARKETS, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["country_code", "market", "region", "is_aggregate",
                         "language_bloc", "chart_days", "chart_slots"])
        bloc_of = defaultdict(list)
        for language, codes in LANGUAGE_BLOC.items():
            for code in codes:
                bloc_of[code].append(language)
        days = Counter(country for country, _ in best)
        for country in sorted(per_country):
            market, region = MARKET_INFO.get(country, (country.upper(), "Unknown"))
            writer.writerow([country, market, region, 1 if country == "global" else 0,
                             "|".join(bloc_of.get(country, [])),
                             days[country], per_country[country]])

    months = sorted(per_month)
    with open(LOG, "w", encoding="utf-8") as f:
        f.write("02_clean_data.py cleaning log\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"captures read               {len(files):,}\n")
        f.write(f"distinct country-days kept  {len(best):,}\n")
        f.write(f"chart slots written         {rows_written:,}\n")
        f.write(f"markets                     {len(per_country)}\n")
        f.write(f"period                      {months[0]} to {months[-1]}\n")
        f.write(f"captures with no date in page title (capture date used): {undated}\n\n")
        f.write("dropped rows\n")
        for reason, count in dropped.most_common():
            f.write(f"  {reason:<32} {count:,}\n")
        f.write("\nchart depth (rows per capture) - small markets did not fill 200\n")
        for band, count in sorted(depth_bands.items()):
            f.write(f"  {band:<32} {count:,} captures\n")
        f.write("\nchart days per market\n")
        for country in sorted(days, key=lambda c: -days[c]):
            market = MARKET_INFO.get(country, (country.upper(),))[0]
            f.write(f"  {country:<7} {market:<24} {days[country]:>4} days"
                    f"   {per_country[country]:>7,} slots\n")

    print(f"\n{rows_written:,} chart slots across {len(per_country)} markets, "
          f"{months[0]} to {months[-1]}")
    print(f"  {os.path.normpath(OUT)}")
    print(f"  {os.path.normpath(MARKETS)}")
    print(f"  {os.path.normpath(LOG)}")
    print("\nDone. Next step:  python3 scripts/03_build_kpis.py")


if __name__ == "__main__":
    main()
