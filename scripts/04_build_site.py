"""
04_build_site.py
----------------
Generates docs/index.html from data/processed/, so the charts on the site
can never drift from the data. Charts are hand-built inline SVG - no chart
library, no CDN, no tracking.

Run:  python3 scripts/04_build_site.py
No third-party libraries required.
"""

import csv
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
PROC = os.path.join(HERE, "..", "data", "processed")
OUT = os.path.join(HERE, "..", "docs", "index.html")


def load(n):
    with open(os.path.join(PROC, n), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def hbars(rows, value_key, label_key, unit="%", accent="--series-1", vmax=None):
    """Horizontal bars: rows of (label, value). Direct-labelled at the end."""
    W, ML, MR, row_h, gap = 720, 150, 58, 26, 9
    H = len(rows) * (row_h + gap) + 6
    bw = W - ML - MR
    vmax = vmax or max(float(r[value_key]) for r in rows)
    parts = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="chart">']
    for i, r in enumerate(rows):
        v = float(r[value_key])
        y = i * (row_h + gap)
        w = max(v / vmax * bw, 1)
        parts.append(f'<text x="{ML-12}" y="{y+row_h/2+4.5}" class="axis-y">{esc(r[label_key])}</text>')
        parts.append(f'<rect x="{ML}" y="{y}" width="{w:.1f}" height="{row_h}" rx="4" '
                     f'fill="var({accent})"><title>{esc(r[label_key])}: {v:g}{unit}</title></rect>')
        parts.append(f'<text x="{ML+w+9:.1f}" y="{y+row_h/2+4.5}" class="value">{v:g}{unit}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def stacked(rows):
    """Repertoire mix per country: local / bloc / global."""
    W, ML, row_h, gap = 720, 150, 26, 10
    H = len(rows) * (row_h + gap) + 6
    bw = W - ML - 14
    keys = [("local_repertoire_share_pct", "--series-1"),
            ("bloc_repertoire_share_pct", "--series-2"),
            ("global_repertoire_share_pct", "--series-3")]
    names = {"local_repertoire_share_pct": "Local only",
             "bloc_repertoire_share_pct": "Shared with a bloc",
             "global_repertoire_share_pct": "Globally shared"}
    parts = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="Repertoire mix by market">']
    for i, r in enumerate(rows):
        y = i * (row_h + gap)
        parts.append(f'<text x="{ML-12}" y="{y+row_h/2+4.5}" class="axis-y">{esc(r["country"])}</text>')
        x = float(ML)
        for k, col in keys:
            v = float(r[k])
            w = v / 100 * bw
            if w <= 0:
                continue
            parts.append(f'<rect x="{x:.1f}" y="{y}" width="{max(w-2,0.5):.1f}" height="{row_h}" '
                         f'rx="3" fill="var({col})"><title>{esc(r["country"])} — {names[k]}: {v:g}%</title></rect>')
            if v >= 14:
                parts.append(f'<text x="{x+(w-2)/2:.1f}" y="{y+row_h/2+4.5}" class="bar-label">{v:.0f}%</text>')
            x += w
    parts.append("</svg>")
    return "\n".join(parts)


def breadth_chart(tracks):
    """How many countries tracks chart in - the distribution."""
    bands = [("1 country only", lambda n: n == 1, "--series-1"),
             ("2–5 countries", lambda n: 2 <= n <= 5, "--series-2"),
             ("6–19 countries", lambda n: 6 <= n <= 19, "--series-3"),
             ("20+ countries", lambda n: n >= 20, "--series-4")]
    total = len(tracks)
    counts = [(lbl, sum(1 for t in tracks if fn(int(t["countries_charting"]))), col)
              for lbl, fn, col in bands]
    W, ML, row_h, gap = 720, 150, 34, 12
    H = len(counts) * (row_h + gap)
    bw = W - ML - 120
    mx = max(c for _, c, _ in counts)
    parts = [f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="Track reach distribution">']
    for i, (lbl, c, col) in enumerate(counts):
        y = i * (row_h + gap)
        w = max(c / mx * bw, 1)
        parts.append(f'<text x="{ML-12}" y="{y+row_h/2+4.5}" class="axis-y">{lbl}</text>')
        parts.append(f'<rect x="{ML}" y="{y}" width="{w:.1f}" height="{row_h}" rx="4" fill="var({col})">'
                     f'<title>{lbl}: {c:,} tracks ({c/total:.1%})</title></rect>')
        parts.append(f'<text x="{ML+w+10:.1f}" y="{y+row_h/2+4.5}" class="value">'
                     f'{c:,} <tspan class="dim">({c/total:.0%})</tspan></text>')
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    countries = load("country_metrics.csv")
    regions = load("region_summary.csv")
    tracks = load("track_breadth.csv")

    for c in countries:
        c["_local"] = float(c["local_repertoire_share_pct"])
        c["_cat"] = float(c["catalog_share_pct"])

    most_local = sorted(countries, key=lambda c: -c["_local"])[:14]
    least_local = sorted(countries, key=lambda c: c["_local"])[:14]
    mix_pick = [c for c in countries if c["country"] in (
        "Turkey", "Japan", "Nigeria", "Russia", "Vietnam", "Brazil", "France",
        "Germany", "Mexico", "El Salvador", "United Kingdom", "Australia",
        "Canada", "United States")]
    mix_pick.sort(key=lambda c: -c["_local"])
    catalog_top = sorted(countries, key=lambda c: -c["_cat"])[:10]

    types = Counter(c["market_type"] for c in countries)
    one_only = sum(1 for t in tracks if t["countries_charting"] == "1")
    twenty = sum(1 for t in tracks if int(t["countries_charting"]) >= 20)
    top_global = sorted(tracks, key=lambda t: -int(t["countries_charting"]))[:8]

    rows_html = "\n".join(
        f"<tr><td>{esc(t['title'])}</td><td>{esc(t['primary_artist'])}</td>"
        f"<td class='num'>{t['countries_charting']}</td>"
        f"<td class='num'>{t['days_on_chart']}</td></tr>" for t in top_global)

    region_rows = "\n".join(
        f"<tr><td>{esc(r['region'])}</td><td class='num'>{r['countries']}</td>"
        f"<td class='num'>{r['avg_local_repertoire_share_pct']}%</td>"
        f"<td class='num'>{r['avg_bloc_share_pct']}%</td>"
        f"<td class='num'>{r['avg_catalog_share_pct']}%</td></tr>" for r in regions)

    with open(os.path.join(HERE, "..", "docs", "_template.html"), encoding="utf-8") as f:
        html = f.read()
    repl = {
        "{{chart_most_local}}": hbars(most_local, "local_repertoire_share_pct", "country"),
        "{{chart_least_local}}": hbars(least_local, "local_repertoire_share_pct", "country",
                                       accent="--series-3", vmax=100),
        "{{chart_mix}}": stacked(mix_pick),
        "{{chart_breadth}}": breadth_chart(tracks),
        "{{chart_catalog}}": hbars(catalog_top, "catalog_share_pct", "country", accent="--series-2"),
        "{{top_global_rows}}": rows_html,
        "{{region_rows}}": region_rows,
        "{{n_countries}}": str(len(countries)),
        "{{n_tracks}}": f"{len(tracks):,}",
        "{{pct_one_country}}": f"{one_only/len(tracks)*100:.1f}",
        "{{n_twenty}}": str(twenty),
        "{{pct_twenty}}": f"{twenty/len(tracks)*100:.2f}",
        "{{n_self}}": str(types["Self-supplying"]),
        "{{n_bloc}}": str(types["Bloc-supplied"]),
        "{{n_mixed}}": str(types["Mixed"]),
        "{{max_global_share}}": max(countries, key=lambda c: float(c["global_repertoire_share_pct"]))["global_repertoire_share_pct"],
        "{{max_global_country}}": max(countries, key=lambda c: float(c["global_repertoire_share_pct"]))["country"],
    }
    for k, v in repl.items():
        html = html.replace(k, v)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Wrote {os.path.normpath(OUT)} ({os.path.getsize(OUT)/1024:.0f} KB)")


if __name__ == "__main__":
    main()
