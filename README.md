# No Global Charts
### Where Local Music Wins, Where It Doesn't, and What That Means for Release Strategy

A single day's Spotify charts across **72 countries** — 14,049 chart rows, 7,279 distinct tracks — testing how much of what people actually play is local, and what that means for international release strategy.

**[Read the full analysis →](paper/Global-Repertoire-Shift.md)** · **[Live project site →](https://reby0318.github.io/global-repertoire-shift/)** · **[Companion study →](https://reby0318.github.io/music-market-intelligence/)**

---

## The finding

The industry talks about itself as a borderless business. The charts say otherwise.

| | |
|---|---|
| Charting tracks appearing in **exactly one country** | **81.4%** (5,925 of 7,279) |
| Tracks charting in **20+ countries** | **57** — 0.78% |
| Markets majority-supplied by globally shared repertoire | **0 of 72** |
| Highest global-repertoire share anywhere | 28.0% (Switzerland) |

Markets divide in two:

- **Self-supplying (28)** — most of what charts there charts nowhere else. Turkey 98.4%, Greece 97.6%, Nigeria 95.4%, Vietnam 92.5%, Japan 90.9%.
- **Bloc-supplied (32)** — little unique repertoire, but the shared repertoire is *regional*, usually following a language. El Salvador, Honduras and Nicaragua share Spanish-language repertoire; the UK, Canada and Australia share Anglophone repertoire.

> **Global release strategy is five or six bloc strategies wearing one name.**

**The most important nuance:** a low local share does not mean an open market — it means an integrated bloc. El Salvador charts almost nothing unique, yet only 5% of its chart is globally shared.

---

## Method

**Repertoire breadth** — the number of countries a track charts in — replaces artist nationality, for which no free reliable dataset exists and which language cannot proxy.

**Matching is on Spotify track ID, not title text.** Titles cannot be reconciled across scripts, translations and remix suffixes. One row in this data reads `甲乙丙丁 - 你我怎么两清`; no title match would connect it to anything.

| Measure | Definition |
|---|---|
| Local repertoire share | % of a market's tracks charting in no other market |
| Bloc repertoire share | % charting in 2–19 of 72 markets |
| Global repertoire share | % charting in 20+ |
| Catalog share | % of slots held by tracks charting over 365 days |

Markets below 100 chart rows (Cyprus, Luxembourg, Malta — partial charts) are excluded, leaving 72.

---

## Reproduce it in four commands

No libraries to install. No API keys. No paid accounts. Python 3 only.

```bash
python3 scripts/01_fetch_charts.py    # collect country charts (cached, rate-limited)
python3 scripts/02_clean_data.py      # parse  -> 14,049 rows
python3 scripts/03_build_metrics.py   # measure -> breadth, market type, catalog share
python3 scripts/04_build_site.py      # regenerate the project site from the data
```

**Outputs (`data/processed/`)**

| File | Rows | Contents |
|---|---|---|
| `chart_rows.csv` | 14,049 | One row per country per chart position |
| `track_breadth.csv` | 7,279 | One row per track — reach, age, best rank |
| `country_metrics.csv` | 72 | Headline measures + region + market type |
| `region_summary.csv` | 7 | IFPI-aligned regional roll-up |

Connect Tableau or Excel directly to these.

---

## Data source

Spotify daily country charts via **[kworb.net](https://kworb.net/spotify/)**, which mirrors Spotify's public charts as plain HTML. Spotify retired its own chart downloads and its charts site now requires a login, so a public mirror is the only free route. Collection is rate-limited to one request at a time with a delay, and cached so re-runs download nothing. kworb's `robots.txt` permits crawling.

---

## Why this project exists

The companion study, **[Signal vs. Noise](https://github.com/Reby0318/music-market-intelligence)**, measured how the US demand signal degraded across 68 years of Billboard data. Its biggest stated limitation was being US-only — silent on Latin America, MENA and Africa, the regions actually driving growth.

This answers that limitation with a different platform, geography and measure. It also independently corroborates that study's catalog finding: **44% of chart slots worldwide are held by tracks charting over a year**, against 2.2% less than a week old. The catalog effect is not a US phenomenon.

---

## Limitations

1. **One day.** A structural snapshot, not a trend. Repeated collection would make it a time series.
2. **Spotify is not the world** — absent in China, different in Russia, and out-weighed by YouTube in several African and Asian markets.
3. **"Local" is behavioural, not national** — it means "charts nowhere else."
4. **Days on chart proxies age**, not release date.
5. **Breadth thresholds are conventions**, though the headline holds at any "global" threshold above ~12 countries.

Full discussion in [§5 of the paper](paper/Global-Repertoire-Shift.md#5-limitations).

---

## Author

**Rebecca Wu** — classically trained musician, Master of Music, MBA candidate in Information Technology and Business Analytics.

*Portfolio: [reby0318.github.io](https://reby0318.github.io)* · *LinkedIn: [tingyun-wu](https://www.linkedin.com/in/tingyun-wu/)*

## License

Code and analysis: MIT (see [LICENSE](LICENSE)). Chart data is used for non-commercial research. Spotify is a trademark of Spotify AB, which is not affiliated with this project.
