# Findings

Every figure below is produced by `scripts/03_build_kpis.py` and written to
`data/processed/`. Nothing here is typed by hand. The machine-written version
of this summary is `data/processed/headline_numbers.txt`, regenerated on every
run; this file is the readable one.

**Panel:** 886,825 chart slots · 74 markets (72 with a trend) · 84,498 tracks · 18,557 artists ·
28 quarters, 2019Q1–2026Q3.

---

## 1. Local repertoire is taking the growth markets

`region_quarter_kpis.csv`

| Region | 2019Q1, unless noted | 2026Q3 | Change |
|---|---|---|---|
| Latin America | 34.7% | 68.3% | +33.6 pp |
| Asia | 45.3% | 76.9% | +31.6 pp |
| Middle East & North Africa | 55.4% (2021Q4) | 85.4% | +30.0 pp |
| Sub-Saharan Africa | 71.1% (2023Q1) | 92.8% | +21.6 pp |
| Europe | 46.3% | 60.6% | +14.3 pp |
| USA & Canada | 15.2% | 16.7% | +1.5 pp |
| Australasia | 8.3% | 5.1% | −3.2 pp |

The Middle East & North Africa starts in 2021Q4 and Sub-Saharan Africa in 2023Q1, the first quarters with at least two markets reporting, so their changes cover fewer years.

Rising in **55 of 72** markets (45 with r² of 0.3 or more). Median **+2.03 pp/year**. Markets with a local
majority of charted streams: **18 → 32**.

## 2. Segments

`market_summary.csv`, column `segment`

| Segment | Markets |
|---|---|
| Closing — local majority, still rising | 28 |
| Localising — imports lead, local gaining fast | 19 |
| Open — import-led and stable | 17 |
| Settled local — local majority, flat | 4 |
| Opening — imports gaining | 4 |

Only 17 of 72 markets are import-led *and* not moving.

## 3. The origin-free control agrees

`market_quarter_kpis.csv`, columns `global_reach_share`,
`global_reach_share_top50`

Share of charted streams going to tracks that reached 16+ markets. Computed
without any origin rule.

| Region | 2019Q1, unless noted | 2026Q3 | Fixed top-50 depth |
|---|---|---|---|
| Latin America | 51.8% | 19.7% | 65.9% → 19.3% |
| Asia | 38.6% | 8.4% | 45.2% → 7.1% |
| Middle East & North Africa | 38.0% (2021Q4) | 9.5% | 41.9% → 7.5% |
| Sub-Saharan Africa | 23.6% (2023Q1) | 3.6% | 20.8% → 1.4% |
| Europe | 41.3% | 27.7% | 44.4% → 26.9% |
| USA & Canada | 57.4% | 55.9% | 80.3% → 63.2% |
| Australasia | 71.2% | 62.5% | 89.2% → 80.2% |

### Within-year reach

`yearly_reach.csv`, from `06_yearly_reach.py`. The table above counts every market a track *ever* reached, so newer tracks have had less time to spread. A fairer test counts reach **within each calendar year**, using only the 60 markets observed in every year compared. The fall holds in all six regions that can be tested (no Sub-Saharan African market has data for every year):

| Region | 2019 | 2026 |
|---|---|---|
| Middle East & North Africa | 47.7% | **15.3%** |
| Latin America | 46.1% | **18.5%** |
| Asia | 35.5% | **7.7%** |
| Europe | 38.8% | **28.3%** |
| Australasia | 71.3% | **54.1%** |
| USA & Canada | 60.1% | **47.4%** |

## 4. Robustness: it is not chart deepening

`market_summary.csv`, columns `chart_depth_first_year`,
`chart_depth_latest_year`, `top50_trend_pp_per_year`

- Median chart depth **200 → 200**; 8 of 72 markets deepened materially.
- Median local-share trend at fixed top-50 depth **+2.42 pp/yr**, against
  **+2.03** on the full chart — stronger, not weaker.
- **53 of 72** markets rise on both measures; signs disagree in **4**.

## 5. Validation against MusicBrainz

`origin_validation.csv`, `origin_validation.txt`

1,000 artists checked by Spotify artist ID; 847 resolved to a country that is
itself a chart market.

| Artist group | n | Exact | Same language | Same region |
|---|---|---|---|---|
| Rule places them | 533 | 83.3% | 91.9% | 93.8% |
| Charted in 1–2 markets | 298 | 98.7% | 99.0% | 99.7% |
| Charted in 3–15 markets | 192 | 59.4% | 78.1% | 84.9% |
| Below the home-share floor | 314 | 22.3% | 46.8% | 46.5% |

Largest residual disagreements — small markets absorbing a large neighbour's
repertoire: Canada→US (20), Malta→US (13), Singapore→US (12), Ireland→UK (11),
New Zealand→US (10).

**This result removed a measure from the project.** The upper bound of the
local-share band relied on the strongest market of below-floor artists. At
22.3% agreement it is close to noise, so it stays in the CSVs as a diagnostic
and is quoted nowhere.

## 6. Corridors

`repertoire_flow.csv`, latest four quarters, share of the consuming market's
charted streams.

| Corridor | Share |
|---|---|
| Mexico → Guatemala | 49.9% |
| India → Pakistan | 26.9% |
| Mexico → Honduras | 26.7% |
| Mexico → Nicaragua | 26.4% |
| Belarus → Ukraine | 25.8% |
| Mexico → El Salvador | 25.1% |
| Pakistan → India | 20.7% |
| France → Luxembourg | 18.5% |
| Brazil → Portugal | 17.8% |
| Czechia → Slovakia | 17.5% |
| Argentina → Uruguay | 17.1% |
| France → Belgium | 16.4% |
| Indonesia → Malaysia | 16.2% |
| Germany → Austria | 12.6% |

No part of the method knows about borders, languages or diasporas.

## 7. Two kinds of open

`market_summary.csv`, columns `imported_share_latest_year`,
`effective_foreign_sources_latest_year`

Captured — imports are effectively single-sourced:

| Market | Local | Imported | Eff. sources | Source |
|---|---|---|---|---|
| Pakistan | 69.8% | 27.5% | 1.1 | India |
| Ukraine | 48.8% | 31.1% | 2.3 | Belarus |
| Guatemala | 4.7% | 62.1% | 2.4 | Mexico |
| Luxembourg | 6.3% | 27.6% | 3.4 | France |
| Nicaragua | 5.3% | 42.4% | 4.2 | Mexico |
| Honduras | 1.0% | 42.8% | 4.3 | Mexico |
| El Salvador | 0.2% | 38.8% | 4.3 | Mexico |
| Uruguay | 36.8% | 28.7% | 4.7 | Argentina |

Contestable — many suppliers, no incumbent:

| Market | Local | Eff. sources | Trend |
|---|---|---|---|
| Latvia | 24.6% | 12.7 | +2.6 pp/yr |
| Germany | 29.6% | 12.0 | −2.2 pp/yr |
| Switzerland | 2.4% | 11.3 | −0.1 pp/yr |
| Paraguay | 11.4% | 11.2 | +1.2 pp/yr |
| Peru | 7.2% | 10.6 | +0.4 pp/yr |
| New Zealand | 14.0% | 9.6 | −0.6 pp/yr |
| Chile | 32.2% | 9.5 | +4.8 pp/yr |

## 8. Where the method is weakest

`market_summary.csv`, column `bloc_bias_pp` — the gap between local share and
local share when a shared chart language counts as local. Large gaps flag
markets whose local-share figure should be read most cautiously.

Guatemala +61.9 pp · Honduras +42.3 · Nicaragua +41.7 · El Salvador +38.3 ·
Costa Rica +32.9 · Ecuador +32.1 · Uruguay +27.5 · Bolivia +24.8
