"""
06_yearly_reach.py
------------------
A fairer version of the reach test.

The main reach measure counts every market a track EVER charted in. A 2019 track
has had seven years to collect markets and a 2026 track only months, so some of
the fall could be lack of time. This script counts reach inside each calendar
year instead, using only markets observed in every year compared.

Writes data/processed/yearly_reach.csv

Run after 02_clean_data.py:  python3 scripts/06_yearly_reach.py
No third-party libraries required.
"""

import csv
import os
from collections import defaultdict

PROC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "processed")
YEARS = ["2019", "2022", "2024", "2025", "2026"]
GLOBAL_MARKETS = 16


def main():
    streams = defaultdict(lambda: defaultdict(int))      # (year, market) -> track -> streams
    region, ever = {}, defaultdict(set)
    with open(os.path.join(PROC, "chart_slots.csv"), encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["is_aggregate"] != "0":
                continue
            market = r["country_code"]
            region[market] = r["region"]
            ever[r["track_id"]].add(market)
            streams[r["chart_date"][:4], market][r["track_id"]] += int(r["streams"] or 0)

    panel = sorted(m for m in region if all((y, m) in streams for y in YEARS))
    rows = []
    for year in YEARS:
        reach = defaultdict(int)
        for m in panel:
            for track in streams[year, m]:
                reach[track] += 1
        total, in_year, all_time = defaultdict(int), defaultdict(int), defaultdict(int)
        for m in panel:
            for track, s in streams[year, m].items():
                total[region[m]] += s
                in_year[region[m]] += s * (reach[track] >= GLOBAL_MARKETS)
                all_time[region[m]] += s * (len(ever[track]) >= GLOBAL_MARKETS)
        for g in sorted(total):
            rows.append({"year": year, "region": g,
                         "markets": sum(region[m] == g for m in panel),
                         "share_16plus_within_year": round(100 * in_year[g] / total[g], 1),
                         "share_16plus_all_time": round(100 * all_time[g] / total[g], 1)})

    with open(os.path.join(PROC, "yearly_reach.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    print(f"{len(panel)} markets observed in every year. Share of streams to tracks "
          f"reaching {GLOBAL_MARKETS}+ of them within the year:")
    for g in sorted({r["region"] for r in rows}):
        print("  %-28s" % g, "  ".join(
            f"{r['year']} {r['share_16plus_within_year']:.1f}%" for r in rows if r["region"] == g))


if __name__ == "__main__":
    main()
