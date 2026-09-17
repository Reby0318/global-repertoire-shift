"""
05_build_site.py
----------------
Generates docs/index.html - the free GitHub Pages project site - directly from
data/processed/, so nothing on the page can drift from the data behind it.

Charts are hand-built inline SVG: no chart library, no CDN, no tracking, and
the whole page is one self-contained file.

Colour follows the project's validated categorical palette, slots 1-3 only.
Three is the documented all-pairs limit for scatter and small multiples, so no
chart here puts a fourth categorical hue on screen; anything needing more is
faceted instead. Magnitude uses the single-hue blue ramp.

Run:  python3 scripts/05_build_site.py
No third-party libraries required.
"""

import csv
import os
import re
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PROC = os.path.join(HERE, "..", "data", "processed")
OUT = os.path.join(HERE, "..", "docs", "index.html")

SERIES = ["--series-1", "--series-2", "--series-3"]
# Single-hue sequential ramp, light steps first. Used only for magnitude.
BLUE_RAMP = ["#0d366b", "#184f95", "#256abf", "#3987e5", "#5598e7",
             "#6da7ec", "#86b6ef", "#9ec5f4", "#b7d3f6", "#cde2fb"]

csv.field_size_limit(10_000_000)


def partial(name):
    with open(os.path.join(HERE, "..", "docs", name), encoding="utf-8") as f:
        return f.read()


def thousands(n):
    return f"{int(n):,}"


def numbers(summary, months, flow):
    """
    Every figure quoted in the page prose, read out of the processed tables so
    the words on the page can never drift from the data behind them.
    """
    tracks = load("track_origins.csv")
    markets = [r for r in load("markets.csv") if r["is_aggregate"] == "0"]
    all_quarters = sorted({r["chart_quarter"] for r in months})
    slots = sum(int(r["chart_slots"]) for r in months)

    def pretty(quarter):
        y, q = quarter.split("Q")
        return f"Q{q} {y}"

    out = {
        "n_markets": str(len(markets)),
        "n_markets_with_trend": str(len(summary)),
        "n_slots": thousands(slots),
        "n_tracks": thousands(len(tracks)),
        "n_artists": thousands(len({r["artist_id"] for r in tracks})),
        "period": f"{pretty(all_quarters[0])} – {pretty(all_quarters[-1])}",
        "n_quarters": str(len(all_quarters)),
    }

    # regional rollup figures quoted in the prose
    region = load("region_quarter_kpis.csv")
    by_region = defaultdict(list)
    for r in region:
        by_region[r["region"]].append(r)
    for name, series in by_region.items():
        series.sort(key=lambda r: r["chart_quarter"])
        slug = re.sub(r"[^a-z]+", "_", name.lower()).strip("_")
        a, b = series[0], series[-1]
        out[f"{slug}_local_first"] = f"{float(a['local_share_streams'])*100:.1f}%"
        out[f"{slug}_local_now"] = f"{float(b['local_share_streams'])*100:.1f}%"
        out[f"{slug}_local_change"] = f"{(float(b['local_share_streams'])-float(a['local_share_streams']))*100:+.1f}"
        out[f"{slug}_reach_first"] = f"{float(a['global_reach_share'])*100:.1f}%"
        out[f"{slug}_reach_now"] = f"{float(b['global_reach_share'])*100:.1f}%"

    # how many markets move which way
    rising = [r for r in summary if float(r["trend_pp_per_year"]) > 0]
    both = [r for r in summary if float(r["trend_pp_per_year"]) > 0
            and float(r["top50_trend_pp_per_year"]) > 0]
    out["n_rising"] = str(len(rising))
    out["n_rising_both"] = str(len(both))
    out["median_trend"] = f"{sorted(float(r['trend_pp_per_year']) for r in summary)[len(summary)//2]:+.1f}"
    out["n_global_repertoire_pct"] = \
        f"{sum(1 for t in tracks if t['has_home_market'] == '0')/len(tracks)*100:.1f}%"

    validation = os.path.join(PROC, "origin_validation.csv")
    if os.path.exists(validation):
        rows = load("origin_validation.csv")
        usable = [r for r in rows
                  if r["musicbrainz_country"] and r["in_chart_panel"] == "1"]

        def rate(field, subset):
            return (f"{sum(int(r[field]) for r in subset)/len(subset)*100:.0f}%"
                    if subset else "n/a")

        placed = [r for r in usable if r["has_home_market"] == "1"]
        diffuse = [r for r in usable if r["has_home_market"] == "0"]
        single = [r for r in usable if r["reach_class"] == "Single-market"]
        out["n_validated"] = thousands(len(rows))
        out["n_resolved"] = thousands(len(usable))
        out["exact_agreement"] = rate("exact_match", usable)
        out["bloc_agreement"] = rate("bloc_match", usable)
        out["region_agreement"] = rate("region_match", usable)
        out["n_placed"] = thousands(len(placed))
        out["placed_exact"] = rate("exact_match", placed)
        out["placed_bloc"] = rate("bloc_match", placed)
        out["diffuse_exact"] = rate("exact_match", diffuse)
        out["single_market_exact"] = rate("exact_match", single)
    return out


def load(name):
    with open(os.path.join(PROC, name), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def table(headers, rows, aligns=None):
    """A plain HTML table, wrapped so it scrolls rather than breaking the page."""
    aligns = aligns or ["" for _ in headers]
    head = "".join(f"<th>{esc(h)}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(
            f'<td class="{a}">{cell}</td>' for cell, a in zip(r, aligns)
        ) + "</tr>" for r in rows)
    return (f'<div class="tw"><table><thead><tr>{head}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def month_x(month):
    year, mon = month.split("-")
    return int(year) + (int(mon) - 1) / 12.0


# ------------------------------------------------------------------ charts

def small_multiples(panels, y_lo, y_hi, cols=3):
    """
    One small line chart per region, all on the same y scale so the panels can
    be compared by eye. A single hue throughout - the panel title carries
    identity, so colour has no work to do and should not pretend otherwise.

    panels: list of (title, [(x, y)], note)
    """
    W = 720
    pw, ph = (W - (cols - 1) * 18) / cols, 132
    label_h, gap = 34, 30
    rows = (len(panels) + cols - 1) // cols
    H = rows * (label_h + ph + gap)
    parts = [f'<svg viewBox="0 0 {W} {H:.0f}" class="chart" role="img" '
             f'aria-label="Local repertoire share by region">']

    for i, (title, points, note) in enumerate(panels):
        col, row = i % cols, i // cols
        ox = col * (pw + 18)
        oy = row * (label_h + ph + gap)
        xs = [p[0] for p in points]
        x0, x1 = min(xs), max(xs)

        def px(x, ox=ox, x0=x0, x1=x1):
            return ox + (x - x0) / max(x1 - x0, 1e-9) * pw

        def py(v, oy=oy):
            return oy + label_h + ph - (v - y_lo) / (y_hi - y_lo) * ph

        parts.append(f'<text x="{ox:.1f}" y="{oy+13}" class="bar-title">{esc(title)}</text>')
        parts.append(f'<text x="{ox:.1f}" y="{oy+27}" class="axis-x">{esc(note)}</text>')
        # baseline and 50% reference
        for value, cls in ((y_lo, "grid"), (50.0, "grid ref")):
            if y_lo <= value <= y_hi:
                y = py(value)
                parts.append(f'<line x1="{ox:.1f}" y1="{y:.1f}" x2="{ox+pw:.1f}" '
                             f'y2="{y:.1f}" class="{cls}"/>')
        d = " ".join(("M" if j == 0 else "L") + f"{px(x):.1f},{py(v):.1f}"
                     for j, (x, v) in enumerate(points))
        parts.append(f'<path d="{d}" fill="none" stroke="var(--series-1)" '
                     f'stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
        last_x, last_v = points[-1]
        parts.append(f'<circle cx="{px(last_x):.1f}" cy="{py(last_v):.1f}" r="4" '
                     f'fill="var(--series-1)"/>')
        parts.append(f'<text x="{px(last_x)-6:.1f}" y="{py(last_v)-10:.1f}" '
                     f'class="callout" text-anchor="end">{last_v:.0f}%</text>')
        for x, v in points:
            parts.append(f'<g class="pt"><circle cx="{px(x):.1f}" cy="{py(v):.1f}" '
                         f'r="7" fill="transparent"/><title>{int(x)}: {v:.1f}%</title></g>')
    parts.append("</svg>")
    return "\n".join(parts)


def dumbbell(rows, x_lo=0.0, x_hi=100.0):
    """
    rows: (label, then_value, now_value, note). Two dots joined by a rule, so
    the eye reads the distance travelled rather than two bar lengths.
    """
    W, ML, MR = 720, 168, 96
    row_h, gap = 26, 12
    H = len(rows) * (row_h + gap) + 34
    pw = W - ML - MR
    parts = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" '
             f'aria-label="Local repertoire share, first year against latest year">']

    def px(v):
        return ML + (v - x_lo) / (x_hi - x_lo) * pw

    for tick in range(int(x_lo), int(x_hi) + 1, 25):
        parts.append(f'<line x1="{px(tick):.1f}" y1="6" x2="{px(tick):.1f}" '
                     f'y2="{H-28}" class="grid"/>')
        parts.append(f'<text x="{px(tick):.1f}" y="{H-10}" class="axis-x">{tick}%</text>')

    for i, (label, then, now, note) in enumerate(rows):
        y = 16 + i * (row_h + gap) + row_h / 2
        parts.append(f'<text x="{ML-12}" y="{y+4:.1f}" class="axis-y">{esc(label)}</text>')
        parts.append(f'<line x1="{px(then):.1f}" y1="{y:.1f}" x2="{px(now):.1f}" '
                     f'y2="{y:.1f}" stroke="var(--border-strong)" stroke-width="3" '
                     f'stroke-linecap="round"/>')
        parts.append(f'<circle cx="{px(then):.1f}" cy="{y:.1f}" r="5" '
                     f'fill="var(--surface-1)" stroke="var(--border-strong)" '
                     f'stroke-width="2"><title>{esc(label)} at the start: {then:.1f}%</title></circle>')
        parts.append(f'<circle cx="{px(now):.1f}" cy="{y:.1f}" r="5.5" '
                     f'fill="var(--series-1)" stroke="var(--surface-1)" stroke-width="2">'
                     f'<title>{esc(label)} now: {now:.1f}%</title></circle>')
        parts.append(f'<text x="{W-MR+10}" y="{y+4:.1f}" class="value">{esc(note)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def ranked_bars(rows, x_hi, unit="%", ramp=True, label="Ranked markets"):
    """rows: (label, value, note). Magnitude, so one hue, darkest at the top."""
    W, ML, MR = 720, 168, 104
    row_h, gap = 28, 10
    H = len(rows) * (row_h + gap) + 8
    pw = W - ML - MR
    parts = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" '
             f'aria-label="{esc(label)}">']
    for i, (label, value, note) in enumerate(rows):
        y = i * (row_h + gap) + 4
        w = max(value / x_hi * pw, 1.0)
        fill = BLUE_RAMP[min(i * len(BLUE_RAMP) // max(len(rows), 1), len(BLUE_RAMP) - 1)] \
            if ramp else "var(--series-1)"
        parts.append(f'<text x="{ML-12}" y="{y+row_h/2+4:.1f}" class="axis-y">{esc(label)}</text>')
        parts.append(f'<rect x="{ML}" y="{y}" width="{w:.1f}" height="{row_h}" rx="4" '
                     f'fill="{fill}"><title>{esc(label)}: {value:.1f}{unit} — {esc(note)}'
                     f'</title></rect>')
        parts.append(f'<text x="{ML+w+10:.1f}" y="{y+row_h/2+4:.1f}" class="value">'
                     f'{value:.1f}{unit}</text>')
        parts.append(f'<text x="{W-6}" y="{y+row_h/2+4:.1f}" class="axis-x" '
                     f'text-anchor="end">{esc(note)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def stacked_area(points, keys, labels):
    """
    100% stacked area over time, three categories. Three is the palette's
    all-pairs limit and this chart uses exactly three.

    points: list of (x, {key: share})
    """
    W, H = 720, 320
    ML, MR, MT, MB = 44, 14, 14, 34
    pw, ph = W - ML - MR, H - MT - MB
    xs = [p[0] for p in points]
    x0, x1 = min(xs), max(xs)

    def px(x):
        return ML + (x - x0) / max(x1 - x0, 1e-9) * pw

    def py(v):
        return MT + ph - v * ph

    parts = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" '
             f'aria-label="Repertoire mix by how far a track travelled">']
    for i in range(5):
        v = i / 4
        parts.append(f'<line x1="{ML}" y1="{py(v):.1f}" x2="{W-MR}" y2="{py(v):.1f}" '
                     f'class="grid"/>')
        parts.append(f'<text x="{ML-8}" y="{py(v)+4:.1f}" class="axis-y">{v*100:.0f}%</text>')
    for year in range(int(x0), int(x1) + 1):
        if year % 2 == 0:
            parts.append(f'<text x="{px(year):.1f}" y="{H-MB+20}" class="axis-x">{year}</text>')

    base = [0.0] * len(points)
    for k, key in enumerate(keys):
        top = [base[i] + p[1].get(key, 0.0) for i, p in enumerate(points)]
        up = " ".join(("M" if i == 0 else "L") + f"{px(p[0]):.1f},{py(top[i]):.1f}"
                      for i, p in enumerate(points))
        down = " ".join(f"L{px(points[i][0]):.1f},{py(base[i]):.1f}"
                        for i in range(len(points) - 1, -1, -1))
        parts.append(f'<path d="{up} {down} Z" fill="var({SERIES[k]})" '
                     f'stroke="var(--surface-1)" stroke-width="2"/>')
        # one direct label, placed in the thickest part of the band
        widths = [top[i] - base[i] for i in range(len(points))]
        j = widths.index(max(widths))
        if widths[j] > 0.10:
            parts.append(f'<text x="{px(points[j][0]):.1f}" '
                         f'y="{(py(top[j])+py(base[j]))/2+4:.1f}" class="bar-label" '
                         f'text-anchor="middle">{esc(labels[key])} {widths[j]*100:.0f}%</text>')
        base = top

    for i, (x, shares) in enumerate(points):
        tip = " · ".join(f"{labels[k]} {shares.get(k,0)*100:.0f}%" for k in keys)
        parts.append(f'<g class="pt"><rect x="{px(x)-8:.1f}" y="{MT}" width="16" '
                     f'height="{ph}" fill="transparent"/><title>{int(x)}: {tip}</title></g>')
    parts.append("</svg>")
    return "\n".join(parts)


def quadrant(points, x_hi=100.0, y_lo=-6.0, y_hi=10.0):
    """
    points: (label, x_local_share, y_trend_pp, highlight). One hue: the axes
    carry the meaning, and a second hue here would encode nothing.
    """
    W, H = 720, 400
    ML, MR, MT, MB = 52, 20, 20, 44
    pw, ph = W - ML - MR, H - MT - MB

    def px(v):
        return ML + v / x_hi * pw

    def py(v):
        return MT + ph - (v - y_lo) / (y_hi - y_lo) * ph

    parts = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" '
             f'aria-label="Local repertoire share against its trend, by market">']
    for tick in range(0, int(x_hi) + 1, 20):
        parts.append(f'<line x1="{px(tick):.1f}" y1="{MT}" x2="{px(tick):.1f}" '
                     f'y2="{MT+ph}" class="grid"/>')
        parts.append(f'<text x="{px(tick):.1f}" y="{H-MB+20}" class="axis-x">{tick}%</text>')
    for tick in range(int(y_lo), int(y_hi) + 1, 2):
        parts.append(f'<line x1="{ML}" y1="{py(tick):.1f}" x2="{W-MR}" '
                     f'y2="{py(tick):.1f}" class="grid"/>')
        parts.append(f'<text x="{ML-8}" y="{py(tick)+4:.1f}" class="axis-y">{tick:+d}</text>')
    parts.append(f'<line x1="{ML}" y1="{py(0):.1f}" x2="{W-MR}" y2="{py(0):.1f}" '
                 f'class="grid ref"/>')
    parts.append(f'<line x1="{px(50):.1f}" y1="{MT}" x2="{px(50):.1f}" '
                 f'y2="{MT+ph}" class="grid ref"/>')
    parts.append(f'<text x="{ML+6}" y="{MT+16}" class="axis-x">imports lead, '
                 f'local gaining</text>')
    parts.append(f'<text x="{W-MR-6}" y="{MT+16}" class="axis-x" text-anchor="end">'
                 f'local majority, still rising</text>')
    parts.append(f'<text x="{ML+6}" y="{MT+ph-8}" class="axis-x">import-led, opening '
                 f'further</text>')
    parts.append(f'<text x="{W-MR-6}" y="{MT+ph-8}" class="axis-x" text-anchor="end">'
                 f'local majority, slipping</text>')

    for label, x, y, highlight in points:
        cx, cy = px(x), py(max(min(y, y_hi), y_lo))
        r = 5.5 if highlight else 4
        parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" '
                     f'fill="var(--series-1)" fill-opacity="{0.95 if highlight else 0.45}" '
                     f'stroke="var(--surface-1)" stroke-width="2">'
                     f'<title>{esc(label)}: {x:.0f}% local, {y:+.1f} pp/yr</title></circle>')
        if highlight:
            anchor = "end" if cx > ML + pw * 0.62 else "start"
            dx = -9 if anchor == "end" else 9
            parts.append(f'<text x="{cx+dx:.1f}" y="{cy+4:.1f}" class="callout" '
                         f'text-anchor="{anchor}">{esc(label)}</text>')
    parts.append(f'<text x="{ML+pw/2:.1f}" y="{H-6}" class="axis-x" '
                 f'text-anchor="middle">local share of charted streams, latest year</text>')
    parts.append("</svg>")
    return "\n".join(parts)


# ------------------------------------------------------------------ build

def yearly(series, field, key="chart_quarter"):
    """Collapse a quarterly series to calendar-year means."""
    buckets = defaultdict(list)
    for r in series:
        buckets[int(r[key][:4])].append(float(r[field]))
    return [(y, sum(v) / len(v)) for y, v in sorted(buckets.items())]


def main():
    summary = load("market_summary.csv")
    region = load("region_quarter_kpis.csv")
    months = load("market_quarter_kpis.csv")
    flow = load("repertoire_flow.csv")

    # 1. local share by region, small multiples
    by_region = defaultdict(list)
    for r in region:
        by_region[r["region"]].append(r)
    order = ["Latin America", "Sub-Saharan Africa", "Middle East & North Africa",
             "Asia", "Europe", "Australasia", "USA & Canada"]
    panels = []
    for name in order:
        rows = sorted(by_region.get(name, []), key=lambda r: r["chart_quarter"])
        if len(rows) < 12:
            continue
        pts = [(y, v * 100) for y, v in yearly(rows, "local_share_streams")]
        n_markets = max(int(r["markets"]) for r in rows)
        change = pts[-1][1] - pts[0][1]
        panels.append((name, pts, f"{n_markets} markets · {change:+.0f} pp"))

    # 2. fastest localising markets
    trend = sorted(summary, key=lambda r: -float(r["trend_pp_per_year"]))
    fastest = [(r["market"], float(r["local_share_first_year"]) * 100,
                float(r["local_share_latest_year"]) * 100,
                f"{float(r['trend_pp_per_year']):+.1f} pp/yr")
               for r in trend[:12]]

    # 3. most open markets
    openest = sorted(summary, key=lambda r: float(r["local_share_latest_year"]))[:12]
    open_rows = [(r["market"], float(r["openness_latest_year"]) * 100,
                  f"{float(r['effective_foreign_sources_latest_year']):.1f} sources")
                 for r in openest]

    # 4. reach mix over time, world aggregate weighted by charted streams
    agg = defaultdict(lambda: defaultdict(float))
    for r in months:
        year = int(r["chart_quarter"][:4])
        weight = float(r["total_streams"])
        agg[year]["w"] += weight
        for key in ("single_market_reach_share", "regional_reach_share",
                    "global_reach_share"):
            agg[year][key] += float(r[key]) * weight
    reach_points = []
    for year in sorted(agg):
        w = agg[year]["w"] or 1.0
        reach_points.append((year, {
            k: agg[year][k] / w for k in
            ("single_market_reach_share", "regional_reach_share",
             "global_reach_share")}))
    reach_labels = {
        "single_market_reach_share": "Charted in 1–2 markets",
        "regional_reach_share": "3–15 markets",
        "global_reach_share": "16+ markets",
    }

    # 5. level against trend
    notable = {r["market"] for r in trend[:5]} | {r["market"] for r in trend[-4:]} \
        | {r["market"] for r in openest[:4]} \
        | {"United States", "Brazil", "Japan", "India", "Nigeria", "Mexico"}
    quad = [(r["market"], float(r["local_share_latest_year"]) * 100,
             float(r["trend_pp_per_year"]), r["market"] in notable)
            for r in summary]

    # 6. biggest import corridors
    corridors = sorted((r for r in flow if r["flow_type"] == "Imported"),
                       key=lambda r: -float(r["share_of_consuming_market"]))[:12]
    corridor_rows = [
        (f"{r['origin_market']} → {r['consuming_market']}",
         float(r["share_of_consuming_market"]) * 100,
         r["consuming_region"]) for r in corridors]

    # Two kinds of "open", separated by how concentrated the imports are.
    gatekeepers = sorted(
        (r for r in summary if float(r["imported_share_latest_year"]) > 0.25),
        key=lambda r: float(r["effective_foreign_sources_latest_year"]))[:8]
    open_shelf = sorted(
        (r for r in summary if float(r["local_share_latest_year"]) < 0.35),
        key=lambda r: -float(r["effective_foreign_sources_latest_year"]))[:8]

    def strategy_rows(rows_):
        return [(esc(r["market"]),
                 f'{float(r["local_share_latest_year"])*100:.1f}%',
                 f'{float(r["imported_share_latest_year"])*100:.1f}%',
                 f'{float(r["effective_foreign_sources_latest_year"]):.1f}',
                 esc(r["top_foreign_source"]),
                 f'{float(r["trend_pp_per_year"]):+.1f}') for r in rows_]

    heads = ["Market", "Local", "Imported", "Effective sources",
             "Largest source", "Trend pp/yr"]
    aligns = ["", "num", "num", "num", "", "num"]

    charts = {
        "regions": small_multiples(panels, 0, 100),
        "fastest": dumbbell(fastest),
        "openness": ranked_bars(open_rows, 100.0,
                                label="Markets most open to outside catalog"),
        "reach": stacked_area(
            reach_points,
            ["single_market_reach_share", "regional_reach_share",
             "global_reach_share"], reach_labels),
        "quadrant": quadrant(quad),
        "corridors": ranked_bars(
            corridor_rows, max(v for _l, v, _n in corridor_rows) * 1.1,
            label="Largest repertoire import corridors"),
    }
    legend = "".join(
        f'<span class="key"><i style="background:var({SERIES[i]})"></i>'
        f'{esc(reach_labels[k])}</span>'
        for i, k in enumerate(["single_market_reach_share",
                               "regional_reach_share", "global_reach_share"]))

    page = partial("_template.html")
    # Prose lives in its own partials so the narrative can be edited without
    # touching chart code, and so every number in it comes from the data.
    for slot in ("findings", "strategy"):
        page = page.replace("{{" + slot + "}}", partial(f"_{slot}.html"))
    for key, svg in charts.items():
        page = page.replace("{{" + key + "}}", svg)
    page = page.replace("{{reach_legend}}", legend)
    page = page.replace("{{gatekeepers}}", table(heads, strategy_rows(gatekeepers), aligns))
    page = page.replace("{{open_shelf}}", table(heads, strategy_rows(open_shelf), aligns))

    for token, value in numbers(summary, months, flow).items():
        page = page.replace("{{" + token + "}}", value)

    missing = sorted(set(re.findall(r"\{\{([a-z_0-9]+)\}\}", page)))
    if missing:
        print(f"  WARNING: unfilled placeholders: {', '.join(missing)}")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Wrote {os.path.normpath(OUT)} ({os.path.getsize(OUT)/1024:.0f} KB)")
    print("Preview locally:  python3 -m http.server -d docs 8000")


if __name__ == "__main__":
    main()
