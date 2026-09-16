"""
03_build_metrics.py
-------------------
Turns the tidy chart table into the three summary tables behind the analysis.

THE CORE IDEA
There is no free, reliable dataset saying which country an artist is "from".
So rather than guess at nationality, this project measures repertoire the way
the charts themselves reveal it:

    REPERTOIRE BREADTH = the number of countries a track charts in.

A track charting in one country only is local repertoire, by revealed demand.
A track charting in forty is international repertoire. The measure needs no
metadata, works identically across scripts and languages, and uses Spotify
track IDs so translations and punctuation cannot break the match.

From that, two headline country measures:
  LOCAL REPERTOIRE SHARE - % of a country's charting tracks that chart
                           nowhere else. High = an insular, self-supplying market.
  CATALOG SHARE          - % of chart slots held by tracks on chart over a
                           year. High = the market replays proven music.

OUTPUTS (data/processed/)
  track_breadth.csv    one row per track   - breadth, age, best rank
  country_metrics.csv  one row per country - the headline measures + region
  region_summary.csv   one row per region  - weighted roll-up

Run:  python3 scripts/03_build_metrics.py
No third-party libraries required.
"""

import csv
import os
import statistics
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PROC = os.path.join(HERE, "..", "data", "processed")
SRC = os.path.join(PROC, "chart_rows.csv")

# A country needs at least this many chart rows to be comparable. Spotify
# publishes only a partial chart for a few very small markets (Cyprus had 1
# row, Luxembourg 23, Malta 48); including them would produce meaningless
# percentages next to countries with ~195 rows.
MIN_ROWS = 100

# Catalog threshold: tracks on chart longer than this are not current releases.
CATALOG_DAYS = 365

# Regions follow the groupings IFPI uses in its Global Music Report, so the
# results can be read against published industry growth figures.
REGION = {
    "us": "USA & Canada", "ca": "USA & Canada",
    "gb": "Europe", "ie": "Europe", "fr": "Europe", "de": "Europe",
    "it": "Europe", "es": "Europe", "pt": "Europe", "nl": "Europe",
    "be": "Europe", "at": "Europe", "ch": "Europe", "se": "Europe",
    "no": "Europe", "dk": "Europe", "fi": "Europe", "is": "Europe",
    "pl": "Europe", "cz": "Europe", "sk": "Europe", "hu": "Europe",
    "ro": "Europe", "bg": "Europe", "gr": "Europe", "tr": "Europe",
    "ee": "Europe", "lv": "Europe", "lt": "Europe", "ua": "Europe",
    "ru": "Europe", "by": "Europe", "cy": "Europe", "mt": "Europe",
    "lu": "Europe",
    "br": "Latin America", "mx": "Latin America", "ar": "Latin America",
    "cl": "Latin America", "co": "Latin America", "pe": "Latin America",
    "ec": "Latin America", "bo": "Latin America", "py": "Latin America",
    "uy": "Latin America", "ve": "Latin America", "cr": "Latin America",
    "gt": "Latin America", "hn": "Latin America", "ni": "Latin America",
    "pa": "Latin America", "sv": "Latin America", "do": "Latin America",
    "jp": "Asia", "kr": "Asia", "tw": "Asia", "hk": "Asia", "sg": "Asia",
    "my": "Asia", "th": "Asia", "id": "Asia", "ph": "Asia", "vn": "Asia",
    "in": "Asia", "pk": "Asia", "kz": "Asia",
    "au": "Australasia", "nz": "Australasia",
    "ae": "Middle East & N. Africa", "sa": "Middle East & N. Africa",
    "eg": "Middle East & N. Africa", "ma": "Middle East & N. Africa",
    "il": "Middle East & N. Africa",
    "ng": "Sub-Saharan Africa", "za": "Sub-Saharan Africa",
}


def main():
    if not os.path.exists(SRC):
        sys.exit("Missing chart_rows.csv. Run: python3 scripts/02_clean_data.py")
    with open(SRC, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["rank"] = int(r["rank"])
        r["days"] = int(r["days_on_chart"]) if r["days_on_chart"] else None
        r["is_global"] = r["is_global_chart"] == "1"

    country_rows = [r for r in rows if not r["is_global"]]
    global_tracks = {r["track_id"] for r in rows if r["is_global"]}

    size = Counter(r["country_code"] for r in country_rows)
    included = {c for c, n in size.items() if n >= MIN_ROWS}
    excluded = sorted({r["country"] for r in country_rows
                       if r["country_code"] not in included})
    rows_in = [r for r in country_rows if r["country_code"] in included]

    # ---------------------------------------------------------------- breadth
    # Breadth is computed over included countries only, so a partial micro-chart
    # cannot inflate a track's apparent international reach.
    seen = defaultdict(set)
    for r in rows_in:
        seen[r["track_id"]].add(r["country_code"])
    breadth = {t: len(cs) for t, cs in seen.items()}

    best = {}
    for r in rows_in:
        t = r["track_id"]
        if t not in best or r["rank"] < best[t]["rank"]:
            best[t] = r
    tracks = []
    for t, n in sorted(breadth.items(), key=lambda x: -x[1]):
        r = best[t]
        tracks.append({
            "track_id": t,
            "title": r["title"],
            "primary_artist": r["primary_artist"],
            "countries_charting": n,
            "breadth_band": band(n),
            "best_rank_anywhere": r["rank"],
            "days_on_chart": r["days"] or "",
            "is_catalog": 1 if (r["days"] or 0) > CATALOG_DAYS else 0,
            "on_global_chart": 1 if t in global_tracks else 0,
        })
    write(os.path.join(PROC, "track_breadth.csv"), tracks)

    # -------------------------------------------------------------- countries
    by_country = defaultdict(list)
    for r in rows_in:
        by_country[r["country_code"]].append(r)

    countries = []
    for code, rs in by_country.items():
        ts = {r["track_id"] for r in rs}
        days = [r["days"] for r in rs if r["days"]]
        countries.append({
            "country_code": code,
            "country": rs[0]["country"],
            "region": REGION.get(code, "Other"),
            "chart_rows": len(rs),
            "distinct_tracks": len(ts),
            # headline 1
            "local_repertoire_share_pct": pct(sum(1 for t in ts if breadth[t] == 1), len(ts)),
            # Repertoire shared with a handful of neighbours - typically a
            # language bloc (Spanish-speaking Latin America, the Anglophone
            # markets, the German-speaking ones) rather than worldwide hits.
            "bloc_repertoire_share_pct": pct(sum(1 for t in ts if 2 <= breadth[t] <= 19), len(ts)),
            "global_repertoire_share_pct": pct(sum(1 for t in ts if breadth[t] >= 20), len(ts)),
            "market_type": market_type(
                sum(1 for t in ts if breadth[t] == 1) / len(ts),
                sum(1 for t in ts if 2 <= breadth[t] <= 19) / len(ts)),
            # headline 2
            "catalog_share_pct": pct(sum(1 for d in days if d > CATALOG_DAYS), len(days)),
            "new_release_share_pct": pct(sum(1 for d in days if d <= 7), len(days)),
            "median_days_on_chart": round(statistics.median(days)) if days else "",
            # how much of the market mirrors the worldwide chart
            "global_chart_overlap_pct": pct(len(ts & global_tracks), len(ts)),
            "collaboration_share_pct": pct(
                sum(1 for r in rs if r["is_collaboration"] == "1"), len(rs)),
        })
    countries.sort(key=lambda c: -float(c["local_repertoire_share_pct"]))
    write(os.path.join(PROC, "country_metrics.csv"), countries)

    # ---------------------------------------------------------------- regions
    by_region = defaultdict(list)
    for c in countries:
        by_region[c["region"]].append(c)
    regions = []
    for name, cs in by_region.items():
        regions.append({
            "region": name,
            "countries": len(cs),
            "avg_local_repertoire_share_pct":
                round(statistics.mean(float(c["local_repertoire_share_pct"]) for c in cs), 1),
            "avg_catalog_share_pct":
                round(statistics.mean(float(c["catalog_share_pct"]) for c in cs), 1),
            "avg_global_overlap_pct":
                round(statistics.mean(float(c["global_chart_overlap_pct"]) for c in cs), 1),
            "avg_bloc_share_pct":
                round(statistics.mean(float(c["bloc_repertoire_share_pct"]) for c in cs), 1),
            "self_supplying_markets": sum(1 for c in cs if c["market_type"] == "Self-supplying"),
            "most_local_market": max(cs, key=lambda c: float(c["local_repertoire_share_pct"]))["country"],
            "least_local_market": min(cs, key=lambda c: float(c["local_repertoire_share_pct"]))["country"],
        })
    regions.sort(key=lambda r: -r["avg_local_repertoire_share_pct"])
    write(os.path.join(PROC, "region_summary.csv"), regions)

    print(f"track_breadth.csv     {len(tracks):>6,} rows")
    print(f"country_metrics.csv   {len(countries):>6,} rows")
    print(f"region_summary.csv    {len(regions):>6,} rows")
    print(f"\nCountries included: {len(included)}  (min {MIN_ROWS} chart rows)")
    print(f"Excluded as partial charts: {', '.join(excluded) if excluded else 'none'}")
    print(f"\nWritten to {os.path.normpath(PROC)}")


def market_type(local, bloc):
    """Where a market's repertoire comes from, by simple majority."""
    if local >= 0.5:
        return "Self-supplying"
    if bloc >= 0.5:
        return "Bloc-supplied"
    return "Mixed"


def band(n):
    if n == 1:
        return "1. Local only (1 country)"
    if n <= 5:
        return "2. Regional (2-5)"
    if n <= 19:
        return "3. Cross-border (6-19)"
    return "4. Global (20+)"


def pct(a, b):
    return round(100 * a / b, 1) if b else ""


def write(path, records):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        w.writeheader()
        w.writerows(records)


if __name__ == "__main__":
    main()
