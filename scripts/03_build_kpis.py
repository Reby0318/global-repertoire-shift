"""
03_build_kpis.py
----------------
Turns the tidy chart panel into the analysis tables behind the paper, the
Tableau workbooks and the project site.

THE MEASUREMENT PROBLEM
  "Local repertoire" has no field in the data. Spotify's charts carry no
  nationality, and artist-nationality lookups cover the famous tail well and
  the regional tail badly - exactly backwards for this question.

  So origin is inferred from behaviour. For each track, chart points
  (201 - rank) are summed in every market it charted in, divided by the chart
  days that market contributed WHILE THAT TRACK WAS CHARTING, and pooled up to
  the artist. The artist's strongest market becomes the origin of all their
  tracks.

  Two corrections in that sentence are doing real work, and both were added
  after the first version of this script produced a wrong answer:

  1. The denominator is chart days inside the track's own active window, not
     the market's chart days over the whole study period. With the whole-period
     denominator, a market the Archive captured 40 times looked roughly twice
     as intense as one it captured 76 times, for every short-lived track.

  2. An artist is only given a home market if that market holds at least
     HOME_SHARE_FLOOR of their chart intensity. Some repertoire genuinely has
     no single home in this panel. Bad Bunny is Puerto Rican, Puerto Rico has
     no Spotify chart, and his largest single market holds 8% of his points -
     spread almost evenly across eighteen Spanish-language markets. Forcing an
     argmax on that booked the biggest Latin catalog in the world to Honduras,
     and every table downstream inherited it.

  Repertoire that clears the floor is LOCAL where it charts at home and
  IMPORTED elsewhere. Repertoire that does not clear it is GLOBAL: it belongs
  to no single market, and saying so is more honest than guessing.

  An earlier version of this script reported local share as a BAND, with an
  upper bound that also credited each market with the global repertoire whose
  strongest market it was. 04_validate_origins.py killed that idea: for
  artists the rule declines to place, MusicBrainz agrees with their strongest
  market only 22% of the time, against 83% for artists it does place. The
  candidate market for diffuse repertoire is close to noise, so the upper
  bound is retained in the CSV as a diagnostic and is quoted nowhere.

  Local share is therefore the strict figure throughout, and global repertoire
  is reported as its own class rather than being shared out.

THE PANEL
  Quarterly, not monthly. The Internet Archive did not crawl every country in
  the same month, so a monthly panel swings between 15 and 63 markets and any
  cross-market average is really an average over whichever markets happened to
  be captured. Quarterly, coverage is 60-72 of 72 markets from 2019 onward.
  Quarters covering fewer than MIN_MARKETS_PER_PERIOD markets are dropped.

OUTPUTS (data/processed/)
  track_origins.csv          one row per track: origin, reach, concentration
  market_quarter_kpis.csv    market x quarter: local / imported / global mix
  market_summary.csv         market: level, trend, openness, strategy segment
  repertoire_flow.csv        origin market -> consuming market, latest year
  export_reach.csv           origin market x year: how far its music travels
  region_quarter_kpis.csv    IFPI region x quarter rollup
  headline_numbers.txt       the figures quoted in the paper

Run:  python3 scripts/03_build_kpis.py
No third-party libraries required.
"""

import csv
import math
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PROC = os.path.join(HERE, "..", "data", "processed")
SLOTS = os.path.join(PROC, "chart_slots.csv")
MARKETS = os.path.join(PROC, "markets.csv")

HOME_SHARE_FLOOR = 0.20      # below this, an artist has no identifiable home market
MIN_MARKETS_PER_PERIOD = 50  # a quarter must cover most of the panel to be used
MIN_PERIODS = 12             # three years of quarters before a trend is claimed
RECENT_PERIODS = 4           # "latest year" = the last four quarters
MIN_CHART_SLOTS = 50         # below this a capture is broken, not a short chart

# How widely a track travelled, counted in markets whose Top 200 it reached.
# This is the one measure here that does not depend on the origin rule at all,
# so the headline trend is reported on it as well.
REACH_BANDS = [(2, "Single-market"), (15, "Regional")]

GLOBAL = "__global__"        # origin code for repertoire with no single home

csv.field_size_limit(10_000_000)


# ---------------------------------------------------------------- utilities

def reach_class(n_markets):
    for ceiling, name in REACH_BANDS:
        if n_markets <= ceiling:
            return name
    return "Global"


def quarter_of(chart_date):
    return f"{chart_date[:4]}Q{(int(chart_date[5:7]) - 1) // 3 + 1}"


def quarter_x(quarter):
    """Quarter as a decimal year, so slopes come out per year."""
    year, q = quarter.split("Q")
    return int(year) + (int(q) - 1) / 4.0


def ols_slope(xs, ys):
    """Least-squares slope, intercept and r-squared."""
    n = len(xs)
    if n < 3:
        return 0.0, (sum(ys) / n if n else 0.0), 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return 0.0, my, 0.0
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    intercept = my - slope * mx
    ss_tot = sum((y - my) ** 2 for y in ys)
    ss_res = sum((y - (intercept + slope * x)) ** 2 for x, y in zip(xs, ys))
    return slope, intercept, (0.0 if ss_tot == 0 else 1 - ss_res / ss_tot)


def effective_sources(weights):
    """
    Perplexity of a mix: the number of equally-sized sources that would give
    the same concentration. 50/50 between two scores 2.0; one source scores 1.0.
    Easier to read than entropy in bits and comparable across charts.
    """
    total = sum(weights)
    if total <= 0:
        return 0.0
    entropy = 0.0
    for w in weights:
        if w > 0:
            p = w / total
            entropy -= p * math.log(p)
    return math.exp(entropy)


# ---------------------------------------------------------------- load

def load_markets():
    info, blocs = {}, {}
    with open(MARKETS, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            info[row["country_code"]] = {
                "market": row["market"],
                "region": row["region"],
                "is_aggregate": row["is_aggregate"] == "1",
            }
            blocs[row["country_code"]] = {
                b for b in row["language_bloc"].split("|") if b}
    info[GLOBAL] = {"market": "Global repertoire", "region": "No single market",
                    "is_aggregate": False}
    blocs[GLOBAL] = set()
    return info, blocs


def load_slots():
    rows = []
    with open(SLOTS, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["is_aggregate"] == "1":
                continue                  # never treat the global chart as a market
            rows.append((
                r["country_code"], quarter_of(r["chart_date"]), r["chart_date"],
                int(r["rank"]), r["track_id"], r["artist_id"],
                int(r["streams"] or 0), int(r["chart_depth"]),
            ))
    return rows


def balanced_quarters(rows):
    """Quarters in which most of the panel was actually captured."""
    seen = defaultdict(set)
    for cc, quarter, *_rest in rows:
        seen[quarter].add(cc)
    keep = {q for q, markets in seen.items()
            if len(markets) >= MIN_MARKETS_PER_PERIOD}
    dropped = sorted(set(seen) - keep)
    return keep, dropped, {q: len(m) for q, m in seen.items()}


# ---------------------------------------------------------------- step 1

def assign_origins(rows, labels):
    """
    Give every track an origin market, or mark it as global repertoire.

    Returns {track_id: {...}} and a per-artist diagnostic table.
    """
    points = defaultdict(lambda: defaultdict(float))
    quarters_seen = defaultdict(set)
    market_days = defaultdict(lambda: defaultdict(set))
    streams_by = defaultdict(int)
    markets_of = defaultdict(set)

    for cc, quarter, date, rank, track, artist, streams, _depth in rows:
        points[track][cc] += (201 - rank)
        quarters_seen[track].add(quarter)
        market_days[cc][quarter].add(date)
        streams_by[track] += streams
        markets_of[track].add(cc)

    days_per_quarter = {cc: {q: len(d) for q, d in qs.items()}
                        for cc, qs in market_days.items()}

    # Compare markets only over the window in which the track was charting.
    artist_intensity = defaultdict(lambda: defaultdict(float))
    track_intensity = {}
    for track, by_market in points.items():
        window = quarters_seen[track]
        intensity = {}
        for cc, pts in by_market.items():
            observed = sum(days_per_quarter[cc].get(q, 0) for q in window)
            if observed:
                intensity[cc] = pts / observed
        if not intensity:
            intensity = {cc: pts for cc, pts in by_market.items()}
        track_intensity[track] = intensity
        artist = labels[track]["artist_id"]
        for cc, value in intensity.items():
            artist_intensity[artist][cc] += value

    artist_home = {}
    for artist, markets in artist_intensity.items():
        total = sum(markets.values())
        home = max(markets, key=lambda cc: markets[cc])
        share = markets[home] / total if total else 0.0
        artist_home[artist] = {
            "home": home if share >= HOME_SHARE_FLOOR else GLOBAL,
            "home_candidate": home,
            "home_share": share,
            "markets": len(markets),
            "effective_markets": effective_sources(list(markets.values())),
        }

    origins = {}
    for track, by_market in points.items():
        artist = labels[track]["artist_id"]
        home = artist_home[artist]
        intensity = track_intensity[track]
        track_home = max(intensity, key=lambda cc: intensity[cc]) if intensity else GLOBAL
        total_points = sum(by_market.values())
        origins[track] = {
            "origin": home["home"],
            "artist_home_share": home["home_share"],
            "artist_home_candidate": home["home_candidate"],
            "track_level_origin": track_home,
            "home_concentration":
                by_market.get(home["home_candidate"], 0) / total_points
                if total_points else 0.0,
            "n_markets": len(markets_of[track]),
            "chart_points": total_points,
            "streams": streams_by[track],
            "reach_class": reach_class(len(markets_of[track])),
        }
    return origins, artist_home


# ---------------------------------------------------------------- step 2/3

def build_quarter_kpis(rows, origins, info, blocs):
    agg = defaultdict(lambda: {
        "slots": 0, "local_slots": 0, "top50_slots": 0, "top50_local": 0,
        "top10_slots": 0, "top10_local": 0,
        "streams": 0, "local_streams": 0, "imported_streams": 0,
        "global_streams": 0, "bloc_streams": 0, "local_upper_streams": 0,
        "top50_streams": 0, "top50_global_reach": 0,
        "by_origin": Counter(), "by_reach": Counter(),
        "days": set(), "depth": [],
    })

    for cc, quarter, date, rank, track, _artist, streams, depth in rows:
        a = agg[(cc, quarter)]
        origin = origins[track]["origin"]
        local = origin == cc
        # Upper bound: credit a market with global repertoire whose strongest
        # single market it is, even though that market fell below the floor.
        local_upper = local or (origin == GLOBAL and
                                origins[track]["artist_home_candidate"] == cc)
        a["slots"] += 1
        a["streams"] += streams
        a["days"].add(date)
        a["depth"].append(depth)
        a["by_origin"][origin] += streams
        a["by_reach"][origins[track]["reach_class"]] += streams

        if origin == GLOBAL:
            a["global_streams"] += streams
        elif local:
            a["local_streams"] += streams
            a["local_slots"] += 1
        else:
            a["imported_streams"] += streams
        if local or (origin != GLOBAL and blocs.get(cc, set()) & blocs.get(origin, set())):
            a["bloc_streams"] += streams
        if local_upper:
            a["local_upper_streams"] += streams
        if rank <= 50:
            a["top50_slots"] += 1
            a["top50_local"] += local
            a["top50_streams"] += streams
            if origins[track]["reach_class"] == "Global":
                a["top50_global_reach"] += streams
        if rank <= 10:
            a["top10_slots"] += 1
            a["top10_local"] += local

    out = []
    for (cc, quarter), a in sorted(agg.items()):
        if a["slots"] < MIN_CHART_SLOTS:
            continue
        streams = a["streams"] or 1
        foreign = [(o, s) for o, s in a["by_origin"].items()
                   if o != cc and o != GLOBAL]
        foreign.sort(key=lambda x: -x[1])
        top_src, top_src_streams = (foreign[0] if foreign else ("", 0))
        out.append({
            "country_code": cc,
            "market": info[cc]["market"],
            "region": info[cc]["region"],
            "chart_quarter": quarter,
            "chart_days": len(a["days"]),
            "chart_slots": a["slots"],
            "chart_depth": round(sum(a["depth"]) / len(a["depth"])),
            "total_streams": a["streams"],
            "local_share_streams": a["local_streams"] / streams,
            "local_share_streams_upper": a["local_upper_streams"] / streams,
            "imported_share_streams": a["imported_streams"] / streams,
            "global_share_streams": a["global_streams"] / streams,
            "local_share_slots": a["local_slots"] / a["slots"],
            "local_share_top50": a["top50_local"] / a["top50_slots"] if a["top50_slots"] else 0.0,
            "local_share_top10": a["top10_local"] / a["top10_slots"] if a["top10_slots"] else 0.0,
            "bloc_local_share_streams": a["bloc_streams"] / streams,
            "single_market_reach_share": a["by_reach"]["Single-market"] / streams,
            "regional_reach_share": a["by_reach"]["Regional"] / streams,
            "global_reach_share": a["by_reach"]["Global"] / streams,
            "global_reach_share_top50":
                a["top50_global_reach"] / a["top50_streams"] if a["top50_streams"] else 0.0,
            "n_source_markets": len([o for o in a["by_origin"] if o != GLOBAL]),
            "effective_foreign_sources": effective_sources([s for _o, s in foreign]),
            "top_foreign_source": info[top_src]["market"] if top_src else "",
            "top_foreign_source_code": top_src,
            "top_foreign_share": top_src_streams / streams,
        })
    return out


# ---------------------------------------------------------------- step 4

def segment(level, trend_pp):
    high, rising, falling = level >= 0.50, trend_pp >= 1.0, trend_pp <= -1.0
    if high and rising:
        return "Closing - local majority, still rising"
    if high and falling:
        return "Reopening - local majority, but slipping"
    if high:
        return "Settled local - local majority, flat"
    if rising:
        return "Localising - imports still lead, local gaining fast"
    if falling:
        return "Opening - imports gaining"
    return "Open - import-led and stable"


def build_summary(quarter_kpis, info):
    by_country = defaultdict(list)
    for r in quarter_kpis:
        by_country[r["country_code"]].append(r)
    panel_end = max(r["chart_quarter"] for r in quarter_kpis)

    rows = []
    for cc, series in by_country.items():
        series.sort(key=lambda r: r["chart_quarter"])
        if len(series) < MIN_PERIODS:
            continue
        xs = [quarter_x(r["chart_quarter"]) for r in series]

        def fit(field):
            slope, _i, r2 = ols_slope(xs, [r[field] for r in series])
            return slope * 100, r2

        trend_pp, trend_r2 = fit("local_share_streams")
        bloc_pp, _ = fit("bloc_local_share_streams")
        top50_pp, _ = fit("local_share_top50")
        reach_pp, reach_r2 = fit("global_reach_share")
        reach50_pp, reach50_r2 = fit("global_reach_share_top50")
        upper_pp, _ = fit("local_share_streams_upper")

        recent, first = series[-RECENT_PERIODS:], series[:RECENT_PERIODS]

        def mean(rows_, field):
            return sum(r[field] for r in rows_) / len(rows_)

        level = mean(recent, "local_share_streams")
        src = Counter(r["top_foreign_source_code"] for r in recent)
        top_src = src.most_common(1)[0][0] if src else ""

        rows.append({
            "country_code": cc,
            "market": info[cc]["market"],
            "region": info[cc]["region"],
            "quarters_observed": len(series),
            "first_quarter": series[0]["chart_quarter"],
            "last_quarter": series[-1]["chart_quarter"],
            "is_current": 1 if series[-1]["chart_quarter"] == panel_end else 0,
            "local_share_first_year": mean(first, "local_share_streams"),
            "local_share_latest_year": level,
            # Diagnostic only - see the note at the top of this file.
            "local_share_upper_latest_year": mean(recent, "local_share_streams_upper"),
            "local_share_upper_first_year": mean(first, "local_share_streams_upper"),
            "local_share_upper_trend_pp_per_year": upper_pp,
            "change_pp": (level - mean(first, "local_share_streams")) * 100,
            "trend_pp_per_year": trend_pp,
            "trend_r2": trend_r2,
            "imported_share_latest_year": mean(recent, "imported_share_streams"),
            "global_share_latest_year": mean(recent, "global_share_streams"),
            "global_share_first_year": mean(first, "global_share_streams"),
            "bloc_local_share_latest_year": mean(recent, "bloc_local_share_streams"),
            "bloc_trend_pp_per_year": bloc_pp,
            "bloc_bias_pp": (mean(recent, "bloc_local_share_streams") - level) * 100,
            "local_share_top50_latest_year": mean(recent, "local_share_top50"),
            "local_share_top50_first_year": mean(first, "local_share_top50"),
            "top50_trend_pp_per_year": top50_pp,
            "local_share_top10_latest_year": mean(recent, "local_share_top10"),
            "global_reach_share_latest_year": mean(recent, "global_reach_share"),
            "global_reach_share_first_year": mean(first, "global_reach_share"),
            "global_reach_trend_pp_per_year": reach_pp,
            "global_reach_trend_r2": reach_r2,
            "global_reach_share_top50_latest_year": mean(recent, "global_reach_share_top50"),
            "global_reach_share_top50_first_year": mean(first, "global_reach_share_top50"),
            "global_reach_top50_trend_pp_per_year": reach50_pp,
            "global_reach_top50_trend_r2": reach50_r2,
            "openness_latest_year": 1 - level,
            "effective_foreign_sources_latest_year":
                mean(recent, "effective_foreign_sources"),
            "top_foreign_source": info[top_src]["market"] if top_src else "",
            "chart_depth_first_year": mean(first, "chart_depth"),
            "chart_depth_latest_year": mean(recent, "chart_depth"),
            "avg_quarterly_chart_streams": mean(recent, "total_streams"),
            "segment": segment(level, trend_pp),
        })
    rows.sort(key=lambda r: -r["local_share_latest_year"])
    return rows


# ---------------------------------------------------------------- step 5

def build_flow(quarter_kpis, rows, origins, info):
    quarters = sorted({r["chart_quarter"] for r in quarter_kpis})
    window = set(quarters[-RECENT_PERIODS:])
    flow = defaultdict(Counter)
    consumed = Counter()
    for cc, quarter, _d, _r, track, _a, streams, _dep in rows:
        if quarter not in window:
            continue
        flow[cc][origins[track]["origin"]] += streams
        consumed[cc] += streams

    out = []
    for dest, sources in flow.items():
        if not consumed[dest]:
            continue
        for origin, streams in sources.items():
            share = streams / consumed[dest]
            if share < 0.001:
                continue
            out.append({
                "consuming_market_code": dest,
                "consuming_market": info[dest]["market"],
                "consuming_region": info[dest]["region"],
                "origin_market_code": origin,
                "origin_market": info[origin]["market"],
                "origin_region": info[origin]["region"],
                "flow_type": ("Local" if origin == dest else
                              "Global repertoire" if origin == GLOBAL else "Imported"),
                "streams": streams,
                "share_of_consuming_market": share,
            })
    out.sort(key=lambda r: (r["consuming_market"], -r["share_of_consuming_market"]))
    return out


def build_exports(rows, origins, info, quarters_kept):
    """
    How far each market's repertoire travels, measured size-neutrally.

    Reported twice. The strict count uses only repertoire the rule placed, and
    so credits the United States with very little - most American superstars
    are diffuse enough to be global repertoire. The inclusive count also
    credits each market with the global repertoire whose strongest market it
    is. The first answers "how far does music identifiably from here travel";
    the second answers "how far does music that started here travel". They are
    different questions and the gap between them is itself informative.
    """
    year_streams = defaultdict(lambda: defaultdict(Counter))
    year_incl = defaultdict(lambda: defaultdict(Counter))
    consumed = defaultdict(Counter)
    for cc, quarter, _d, _r, track, _a, streams, _dep in rows:
        if quarter not in quarters_kept:
            continue
        year = int(quarter[:4])
        origin = origins[track]["origin"]
        year_streams[year][cc][origin] += streams
        year_incl[year][cc][origins[track]["artist_home_candidate"]
                            if origin == GLOBAL else origin] += streams
        consumed[year][cc] += streams

    out = []
    for year in sorted(year_streams):
        markets = [cc for cc in year_streams[year] if consumed[year][cc] > 0]
        if len(markets) < MIN_MARKETS_PER_PERIOD:
            continue
        by_origin = defaultdict(list)
        by_origin_incl = defaultdict(list)
        for dest in markets:
            for origin, streams in year_streams[year][dest].items():
                if origin == dest or origin == GLOBAL:
                    continue
                by_origin[origin].append(streams / consumed[year][dest])
            for origin, streams in year_incl[year][dest].items():
                if origin == dest or origin == GLOBAL:
                    continue
                by_origin_incl[origin].append(streams / consumed[year][dest])
        for origin in sorted(set(by_origin) | set(by_origin_incl)):
            shares = by_origin.get(origin, [])
            shares_incl = by_origin_incl.get(origin, [])
            foreign = len(markets) - (1 if origin in markets else 0)
            if not foreign:
                continue
            out.append({
                "origin_market_code": origin,
                "origin_market": info[origin]["market"],
                "origin_region": info[origin]["region"],
                "chart_year": year,
                "foreign_markets_observed": foreign,
                "markets_reached_1pct": sum(1 for s in shares if s >= 0.01),
                "reach_rate": sum(1 for s in shares if s >= 0.01) / foreign,
                "mean_foreign_share": sum(shares) / foreign,
                "max_foreign_share": max(shares) if shares else 0.0,
                "markets_reached_1pct_incl_global":
                    sum(1 for s in shares_incl if s >= 0.01),
                "mean_foreign_share_incl_global": sum(shares_incl) / foreign,
            })
    out.sort(key=lambda r: (r["chart_year"], -r["markets_reached_1pct"]))
    return out


def build_region_kpis(quarter_kpis):
    agg = defaultdict(lambda: {"local": 0.0, "bloc": 0.0, "glob": 0.0,
                               "imported": 0.0, "reach": 0.0, "reach50": 0.0,
                               "upper": 0.0, "total": 0.0, "markets": set()})
    for r in quarter_kpis:
        a = agg[(r["region"], r["chart_quarter"])]
        w = r["total_streams"]
        a["local"] += r["local_share_streams"] * w
        a["bloc"] += r["bloc_local_share_streams"] * w
        a["glob"] += r["global_share_streams"] * w
        a["imported"] += r["imported_share_streams"] * w
        a["reach"] += r["global_reach_share"] * w
        a["reach50"] += r["global_reach_share_top50"] * w
        a["upper"] += r["local_share_streams_upper"] * w
        a["total"] += w
        a["markets"].add(r["country_code"])
    out = []
    for (region, quarter), a in sorted(agg.items()):
        if a["total"] <= 0 or len(a["markets"]) < 2:
            continue
        out.append({
            "region": region,
            "chart_quarter": quarter,
            "markets": len(a["markets"]),
            "local_share_streams": a["local"] / a["total"],
            "local_share_streams_upper": a["upper"] / a["total"],
            "imported_share_streams": a["imported"] / a["total"],
            "global_share_streams": a["glob"] / a["total"],
            "bloc_local_share_streams": a["bloc"] / a["total"],
            "global_reach_share": a["reach"] / a["total"],
            "global_reach_share_top50": a["reach50"] / a["total"],
            "total_streams": a["total"],
        })
    return out


# ---------------------------------------------------------------- write

def write_csv(path, rows, fields=None):
    if not rows:
        print(f"  (nothing to write for {os.path.basename(path)})")
        return
    fields = fields or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"  {os.path.basename(path):<28} {len(rows):>8,} rows")


def main():
    if not os.path.exists(SLOTS):
        sys.exit("chart_slots.csv not found. Run scripts/02_clean_data.py first.")

    info, blocs = load_markets()
    print("Loading the chart panel...")
    raw = load_slots()

    keep, dropped, coverage = balanced_quarters(raw)
    rows = [r for r in raw if r[1] in keep]
    quarters = sorted({r[1] for r in rows})
    print(f"  {len(raw):,} chart slots read; {len(rows):,} kept")
    print(f"  {len(quarters)} quarters covering {MIN_MARKETS_PER_PERIOD}+ markets "
          f"({quarters[0]} to {quarters[-1]})")
    if dropped:
        thin = ", ".join(f"{q} ({coverage[q]})" for q in dropped)
        print(f"  dropped thin quarters: {thin}")

    labels = {}
    with open(SLOTS, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["is_aggregate"] == "1" or r["track_id"] in labels:
                continue
            labels[r["track_id"]] = {"artist_id": r["artist_id"],
                                     "artist": r["artist"],
                                     "title": r["track_title"]}

    print("Assigning each track an origin market...")
    origins, artist_home = assign_origins(rows, labels)
    unassigned = sum(1 for d in origins.values() if d["origin"] == GLOBAL)
    agree = sum(1 for d in origins.values()
                if d["origin"] == d["track_level_origin"])
    print(f"  {len(origins):,} tracks, {len(artist_home):,} artists")
    print(f"  {unassigned:,} tracks ({unassigned/len(origins)*100:.1f}%) have no single "
          f"home market at a {HOME_SHARE_FLOOR:.0%} floor and are counted as global "
          f"repertoire")
    print(f"  artist-level and track-level rules agree on "
          f"{agree/len(origins)*100:.1f}% of assigned tracks")

    print("Building tables...")
    quarter_kpis = build_quarter_kpis(rows, origins, info, blocs)
    summary = build_summary(quarter_kpis, info)
    flow = build_flow(quarter_kpis, rows, origins, info)
    exports = build_exports(rows, origins, info, keep)
    region = build_region_kpis(quarter_kpis)

    track_rows = [{
        "track_id": t,
        "track_title": labels[t]["title"],
        "artist": labels[t]["artist"],
        "artist_id": labels[t]["artist_id"],
        "origin_market_code": "" if d["origin"] == GLOBAL else d["origin"],
        "origin_market": info[d["origin"]]["market"],
        "origin_region": info[d["origin"]]["region"],
        "has_home_market": 0 if d["origin"] == GLOBAL else 1,
        "artist_home_share": d["artist_home_share"],
        "artist_home_candidate": d["artist_home_candidate"],
        "markets_charted": d["n_markets"],
        "reach_class": d["reach_class"],
        "home_concentration": d["home_concentration"],
        "chart_points": d["chart_points"],
        "streams_observed": d["streams"],
    } for t, d in origins.items()]
    track_rows.sort(key=lambda r: -r["chart_points"])

    write_csv(os.path.join(PROC, "track_origins.csv"), track_rows)
    write_csv(os.path.join(PROC, "market_quarter_kpis.csv"), quarter_kpis)
    write_csv(os.path.join(PROC, "market_summary.csv"), summary)
    write_csv(os.path.join(PROC, "repertoire_flow.csv"), flow)
    write_csv(os.path.join(PROC, "export_reach.csv"), exports)
    write_csv(os.path.join(PROC, "region_quarter_kpis.csv"), region)

    write_headlines(summary, region, track_rows, exports, quarters,
                    quarter_kpis, origins)
    print("\nDone. Next step:  python3 scripts/04_validate_origins.py")


def write_headlines(summary, region, tracks, exports, quarters, quarter_kpis,
                    origins):
    path = os.path.join(PROC, "headline_numbers.txt")
    rising = sorted(summary, key=lambda r: -r["trend_pp_per_year"])
    openest = sorted(summary, key=lambda r: r["local_share_latest_year"])

    with open(path, "w", encoding="utf-8") as f:
        w = f.write
        w("Global Repertoire Shift - headline numbers\n")
        w("=" * 72 + "\n\n")
        w(f"Panel                 {quarters[0]} to {quarters[-1]} "
          f"({len(quarters)} quarters)\n")
        w(f"Markets with a trend  {len(summary)}\n")
        w(f"Distinct tracks       {len(tracks):,}\n")
        unassigned = sum(1 for t in tracks if not t["has_home_market"])
        w(f"Global repertoire     {unassigned:,} tracks "
          f"({unassigned/len(tracks)*100:.1f}%) have no single home market\n\n")

        def block(title, rows_, key=lambda r: r["market"]):
            w(title + "\n")
            w(f"  {'market':<24}{'now':>7}{'then':>7}{'pp/yr':>8}{'r2':>6}"
              f"{'top50/yr':>9}{'global':>9}\n")
            for r in rows_:
                w(f"  {key(r):<24}{r['local_share_latest_year']*100:>6.1f}%"
                  f"{r['local_share_first_year']*100:>6.1f}%"
                  f"{r['trend_pp_per_year']:>+8.2f}{r['trend_r2']:>6.2f}"
                  f"{r['top50_trend_pp_per_year']:>+9.2f}"
                  f"{r['global_share_latest_year']*100:>8.1f}%\n")

        block("FASTEST LOCALISING MARKETS (local share of charted streams)",
              rising[:15])
        w("\n")
        block("FASTEST OPENING MARKETS (local share falling)", rising[-10:][::-1])

        w("\nMOST OPEN TO OUTSIDE CATALOG (lowest local share, latest year)\n")
        w(f"  {'market':<24}{'local':>7}{'import':>8}{'global':>8}"
          f"{'eff.src':>9}  top source\n")
        for r in openest[:15]:
            w(f"  {r['market']:<24}{r['local_share_latest_year']*100:>6.1f}%"
              f"{r['imported_share_latest_year']*100:>7.1f}%"
              f"{r['global_share_latest_year']*100:>7.1f}%"
              f"{r['effective_foreign_sources_latest_year']:>9.1f}  "
              f"{r['top_foreign_source']}\n")

        w("\nMOST CLOSED (highest local share, latest year)\n")
        for r in summary[:15]:
            w(f"  {r['market']:<24}{r['local_share_latest_year']*100:>6.1f}%"
              f"{r['imported_share_latest_year']*100:>7.1f}%"
              f"{r['global_share_latest_year']*100:>7.1f}%"
              f"{r['effective_foreign_sources_latest_year']:>9.1f}  "
              f"{r['top_foreign_source']}\n")

        w("\nREGION ROLLUP (stream-weighted, first vs last quarter)\n")
        by_region = defaultdict(list)
        for r in region:
            by_region[r["region"]].append(r)
        w(f"  {'region':<28}{'local first':>13}{'local last':>12}"
          f"{'change':>9}{'global now':>12}\n")
        for reg, series in sorted(by_region.items()):
            series.sort(key=lambda r: r["chart_quarter"])
            a, b = series[0], series[-1]
            w(f"  {reg:<28}{a['local_share_streams']*100:>11.1f}% "
              f"{b['local_share_streams']*100:>10.1f}% "
              f"{(b['local_share_streams']-a['local_share_streams'])*100:>+8.1f}"
              f"{b['global_share_streams']*100:>11.1f}%  from {a['chart_quarter']}\n")
        w(f"  (each region starts in the quarter shown; "
          f"last {max(r['chart_quarter'] for r in region)})\n")

        w("\nSEGMENTS\n")
        for name, n in Counter(r["segment"] for r in summary).most_common():
            w(f"  {name:<52}{n:>3} markets\n")

        years = sorted({r["chart_year"] for r in exports})
        if len(years) >= 2:
            first, last = years[0], years[-1]
            reach = defaultdict(dict)
            for r in exports:
                if r["chart_year"] in (first, last):
                    reach[r["origin_market"]][r["chart_year"]] = \
                        r["markets_reached_1pct"]
            movers = sorted(((m, v.get(first, 0), v.get(last, 0))
                             for m, v in reach.items() if last in v),
                            key=lambda x: -(x[2] - x[1]))
            w(f"\nEXPORT REACH, {first} vs {last} (foreign charts where a market "
              "holds 1%+ of\nstreams). Counts only repertoire the rule could place; "
              "global repertoire\nbelongs to no market by construction and is "
              "excluded.\n")
            w(f"  {'origin market':<24}{first:>7}{last:>7}{'change':>9}\n")
            for market, a, b in movers[:12]:
                w(f"  {market:<24}{a:>7}{b:>7}{b-a:>+9}\n")
            w("  ...\n")
            for market, a, b in movers[-6:]:
                w(f"  {market:<24}{a:>7}{b:>7}{b-a:>+9}\n")

        w("\nORIGIN-FREE CONTROL - share of charted streams going to tracks that\n")
        w("reached 16+ markets. Uses no origin rule at all. The top-50 column\n")
        w("holds chart depth fixed, so a chart filling out cannot cause the move.\n")
        w(f"  {'region':<28}{'first':>9}{'last':>9}{'change':>9}"
          f"{'top50 first':>13}{'top50 last':>12}\n")
        for reg, series in sorted(by_region.items()):
            a, b = series[0], series[-1]
            w(f"  {reg:<28}{a['global_reach_share']*100:>8.1f}%"
              f"{b['global_reach_share']*100:>8.1f}%"
              f"{(b['global_reach_share']-a['global_reach_share'])*100:>+9.1f}"
              f"{a['global_reach_share_top50']*100:>12.1f}%"
              f"{b['global_reach_share_top50']*100:>11.1f}%  from {a['chart_quarter']}\n")

        w("\nLANGUAGE-BLOC BIAS (largest gaps between local and bloc-local share)\n")
        for r in sorted(summary, key=lambda r: -r["bloc_bias_pp"])[:12]:
            w(f"  {r['market']:<24}local {r['local_share_latest_year']*100:>5.1f}%"
              f"   bloc-local {r['bloc_local_share_latest_year']*100:>5.1f}%"
              f"   gap {r['bloc_bias_pp']:>+5.1f} pp\n")

    print(f"  {'headline_numbers.txt':<28} written")


if __name__ == "__main__":
    main()
