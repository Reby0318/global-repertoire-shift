# Global Repertoire Shift
### Where local music is winning, and what that means for catalog strategy

Daily Spotify chart data across **74 markets** (72 with enough history for a trend), measuring how fast local repertoire is
displacing international repertoire market by market — and which markets remain open to
catalog from somewhere else.

**[Read the full paper →](paper/Global-Repertoire-Shift.md)** ·
**[Live project site →](https://Reby0318.github.io/global-repertoire-shift/)** ·

---

## The question

Recorded music grew **6.4% to US$31.7 billion in 2025**. Almost none of that growth came
from the markets the industry was built to serve. **Latin America grew 17.1%. MENA and
Sub-Saharan Africa grew 15.2% each.**

That reframes the catalog question. A recording's value is no longer set only by how it
performs at home — it is set by whether it can travel into the markets that are actually
growing, and whether those markets still have room for repertoire from elsewhere.

A market whose chart is 90% local and still climbing is closed to outside catalog whatever
its revenue growth says. A market whose chart is 40% local and flat is an open shelf. The
two need opposite strategies, and a revenue growth rate cannot tell them apart.

**So: how fast is local repertoire taking each market's chart, and where does that leave
an opening?**

---

## What the data shows

**886,825 chart slots · 74 markets (72 with a trend) · 84,498 tracks · 2019Q1–2026Q3**

| Region | Local share of charted streams, 2019Q1, unless noted | 2026Q3 | Change |
|---|---|---|---|
| Latin America | 34.7% | **68.3%** | +33.6 pp |
| Asia | 45.3% | **76.9%** | +31.6 pp |
| Middle East & North Africa | 55.4% (2021Q4) | **85.4%** | +30.0 pp |
| Sub-Saharan Africa | 71.1% (2023Q1) | **92.8%** | +21.6 pp |
| Europe | 46.3% | **60.6%** | +14.3 pp |
| USA & Canada | 15.2% | 16.7% | +1.5 pp |
| Australasia | 8.3% | 5.1% | −3.2 pp |

The Middle East & North Africa starts in 2021Q4 and Sub-Saharan Africa in 2023Q1, the first quarters with at least two markets reporting, so their changes cover fewer years.

Local repertoire share is rising in **55 of 72 markets** (45 of them with a reasonably clear
trend, r² of 0.3 or more), median **+2.0 pp/year**. Markets
where local repertoire holds a majority of charted streams have gone from **18 to 32**.
Fastest: South Africa +11.7 pp/yr (r²=0.87), Romania +9.8, Mexico +9.7, Hungary +8.7,
Bulgaria +8.4.

### The finding that needs no origin rule

Classify tracks only by how many markets' charts they ever reached — no origin rule
involved. The share of charted streams going to tracks that reached **16+ markets** has
fallen in every region measured:

| Region | 2019Q1, unless noted | 2026Q3 |
|---|---|---|
| Latin America | 51.8% | **19.7%** |
| Asia | 38.6% | **8.4%** |
| Middle East & North Africa | 38.0% (2021Q4) | **9.5%** |
| Sub-Saharan Africa | 23.6% (2023Q1) | **3.6%** |
| Europe | 41.3% | **27.7%** |
| USA & Canada (at fixed top-50 depth) | 80.3% | **63.2%** |

The table above counts every market a track *ever* reached, so newer tracks have had less time to spread. A fairer test counts reach **within each calendar year**, using only the 60 markets observed in every year compared. The fall holds in all six regions that can be tested (no Sub-Saharan African market has data for every year):

| Region | 2019 | 2026 |
|---|---|---|
| Middle East & North Africa | 47.7% | **15.3%** |
| Latin America | 46.1% | **18.5%** |
| Asia | 35.5% | **7.7%** |
| Europe | 38.8% | **28.3%** |
| Australasia | 71.3% | **54.1%** |
| USA & Canada | 60.1% | **47.4%** |

Reproduce it with `python3 scripts/06_yearly_reach.py`.

> **The globally-travelling hit is losing share everywhere — including in the market that
> makes most of them.**

**It is not chart deepening.** Median chart depth is 200 then and 200 now; only 8 of 72
markets deepened materially; and the localising trend is *stronger* at fixed top-50 depth
(+2.42 vs +2.03 pp/yr median). 53 of 72 markets rise on both measures.

### What this adds to earlier research

Over a longer period, Ferreira and Waldfogel (2013) found that the domestic share of music consumption had risen since the 1980s across 22 countries. Bello and Garcia (2021) found that Spotify charts in 39 countries grew more different from one another after 2017.

Earlier work found the same direction in smaller samples: Page and Dalla Riva (2023) documented rising domestic shares in ten European markets, and WIPO economists found mixed national trends in iTunes downloads across 17 countries (2013–2022). This project adds 72 markets over seven years, chart data rebuilt from a public archive, and an origin rule tested against MusicBrainz. Sources are in the paper.

### Low local share is not the same as an open market

Two very different situations look identical in the local-share column. Separating them
takes the **effective number of import sources** — how many equally-sized suppliers would
give the same concentration.

| Captured — one supplier | Local | Imported | Eff. sources | Source |
|---|---|---|---|---|
| Pakistan | 69.8% | 27.5% | **1.1** | India |
| Ukraine | 48.8% | 31.1% | **2.3** | Belarus |
| Guatemala | 4.7% | 62.1% | **2.4** | Mexico |

| Contestable — many suppliers | Local | Eff. sources | Trend |
|---|---|---|---|
| Latvia | 24.6% | 12.7 | +2.6 pp/yr |
| Germany | 29.6% | 12.0 | −2.2 pp/yr |
| Chile | 32.2% | 9.5 | +4.8 pp/yr |

Guatemala's chart is half Mexican. Germany imports from a wide field. Only one of those is
an opportunity for catalog from elsewhere.

### The corridors fall out on their own

Nothing in the method knows about borders, languages or diasporas:

Mexico → Guatemala 49.9% · India → Pakistan 26.9% · Mexico → Honduras 26.7% ·
Belarus → Ukraine 25.8% · Brazil → Portugal 17.8% · Czechia → Slovakia 17.5% ·
Argentina → Uruguay 17.1% · France → Belgium 16.4% · Indonesia → Malaysia 16.2% ·
Germany → Austria 12.6%

---

## How local repertoire is defined

Nationality is not in the data. Spotify's charts carry no country of origin, and
artist-nationality lookups cover famous acts well and regional acts badly — exactly
backwards for this question.

So origin is inferred from behaviour:

```
points(track, market)  = Σ over chart days of (201 − rank)
intensity(track, market) = points / chart days observed in that market
origin market          = the artist's strongest market, pooled over all their tracks
```

Dividing by observed chart days matters — markets were captured a different number of
times, and without it a well-archived market would win on arithmetic alone. Pooling to the
**artist** rather than the track matters too: a Brazilian act's one crossover single that
peaked in Portugal is still Brazilian repertoire.

A chart slot is **local** when the track's origin market is the chart it is sitting on.

### The rule is tested, not asserted

The top 1,000 charted artists are matched to MusicBrainz **by Spotify artist ID** — through
MusicBrainz's stored Spotify URL relationship, never by name, which fails on precisely the
regional acts this project is about.

847 artists resolved to a country that is itself a chart market.

| Artist group | n | Exact | Same chart language |
|---|---|---|---|
| **Rule places them** | 533 | **83.3%** | **91.9%** |
| Charted in 1–2 markets only | 298 | 98.7% | 99.0% |
| Below the 20% home-share floor | 314 | 22.3% | 46.8% |

**The test changed what gets published.** An earlier draft reported local share as a band
whose upper bound credited each market with the global repertoire whose strongest market it
was. At 22.3% agreement that attribution is close to noise, so the upper bound is kept as a
diagnostic and quoted nowhere. Every local-share figure is the strict measure, computed
from the 83%-accurate part.

### Repertoire with no home

An artist gets a home market only if it holds ≥20% of their chart intensity. Bad Bunny is
Puerto Rican, Puerto Rico has no Spotify chart, and his largest single market holds **8.4%**
of his points. Forcing a winner on that assigned the biggest Latin catalog in the world to
Honduras — and made *Italy's largest import source Honduras*. Repertoire below the floor is
counted as **global**: it belongs to no single market. 9.0% of tracks land there.

### And one measure does not depend on the rule at all

| Measure | What it answers | Uses the origin rule? |
|---|---|---|
| Local share of charted streams | How much of what a market plays is its own | Yes |
| Local share of the top 50 | The same at fixed chart depth | Yes |
| **Repertoire reach mix** | Share of streams going to tracks that charted in 1–2, 3–15 or 16+ markets | **No** |

Reach counts markets a track actually reached. It is directly observed and cannot be wrong
about origin, though it favours older tracks; the within-year version corrects for that. Every headline claim is reported on both, and they agree.

---

## Repository contents

```
global-repertoire-shift/
├── paper/          Full research paper (Markdown, Word, HTML)
├── scripts/        6-step Python pipeline (standard library only)
├── data/           Data dictionary + cleaned, analysis-ready CSVs
├── analysis/       Findings summary and full results tables
└── docs/           Project website (GitHub Pages)
```

### The analysis tables

| File | One row per | Use it for |
|---|---|---|
| `market_quarter_kpis.csv` | market × quarter | Trend lines, small multiples |
| `market_summary.csv` | market | Ranked bars, the level-vs-trend map, segments |
| `repertoire_flow.csv` | origin → consuming market | Corridor and geographic views |
| `export_reach.csv` | origin market × year | How far each market's repertoire travels |
| `region_quarter_kpis.csv` | IFPI region × quarter | Regional rollups |
| `yearly_reach.csv` | IFPI region × year | The within-year reach test |
| `track_origins.csv` | track | Drill-down, reach classes |
| `origin_validation.csv` | artist | The MusicBrainz check |

All of them are Tableau-ready as written: `country_code` is ISO 3166-1 alpha-2, which
Tableau geocodes natively, and every measure is already a share or a rate.

---

## Reproduce it

No libraries to install. No API keys. No paid accounts. Python 3 only.

```bash
python3 scripts/01_download_data.py      # read the charts out of the Internet Archive
python3 scripts/02_clean_data.py         # parse + validate  -> the chart-slot panel
python3 scripts/03_build_kpis.py         # build the analysis tables
python3 scripts/04_validate_origins.py   # check the origin rule against MusicBrainz
python3 scripts/05_build_site.py         # regenerate docs/index.html from the data
python3 scripts/06_yearly_reach.py       # the within-year reach test
```

Step 1 takes about 40 minutes on a first run and is **resumable** — it caches every
capture on disk, so stopping and restarting costs nothing, and re-running it picks up any
captures the Archive refused the first time. Steps 2–3 take about a minute. Step 4 takes
about 20 minutes, because MusicBrainz asks for one request per second and the script
honours that. Everything after step 1 re-runs in seconds from cache.

---

## Where the data comes from

In November 2021 Spotify relaunched its charts site. The weekly Top 50 stayed open to
everyone, but the full Top 200 needs a free Spotify login, so there is no longer an open
feed of historical country charts.
kworb.net has published the daily Top 200 for every Spotify chart market since 2017, and
the Internet Archive has been crawling those pages throughout.

This project reads those pages back out of the Archive. Free, public, no account, no API
key — and every row traces to a permanent `web.archive.org` URL that anyone can open and
check.

Full field-by-field documentation: **[data/DATA_DICTIONARY.md](data/DATA_DICTIONARY.md)**.

---

## What this cannot tell you

- **The origin rule books small-market repertoire to its larger neighbour.** Austrian
  records peak in Germany, Uruguayan records in Argentina, Irish records in the UK. Every
  table carries a language-bloc figure alongside the strict one and the gap is reported per
  market, so the markets whose numbers deserve most caution are named rather than hidden.
- **Artists from countries with no Spotify chart cannot be booked home.** A Ghanaian act
  charting in Nigeria reads as Nigerian repertoire. These are statements about repertoire
  *markets*, not nationalities.
- **Charted streams are not market revenue.** Everything here is the Top 200 of each
  market. Rising local share means local repertoire is taking the top of the chart, not
  that it is taking the revenue.
- **One chart day per month is a sample, not a census.** Trends are reported as fitted
  slopes with their r²; a steep slope with a weak fit is treated as noise, not a finding.
- **Charts have got deeper.** Spotify lists only tracks above a stream floor, so a small
  market's "Top 200" genuinely held 53 entries in 2019. Short charts are kept — dropping
  them would delete the early years of exactly the growth markets this is about — and the
  fixed-depth Top 50 measure exists so a chart filling out cannot be mistaken for a
  repertoire shift.

---

## Related

This is the geographic counterpart to
**[Signal vs. Noise](https://github.com/Reby0318/music-market-intelligence)**, which
measured how the industry's demand signal broke using 68 years of Billboard Hot 100 data.
That project's stated limitation was that the Hot 100 is a US chart and says nothing about
Latin America, MENA or Africa — the fastest-growing markets in the world. This is that gap,
measured.

---

## Licence

Code released under the MIT Licence. Chart data read from Internet Archive captures of
kworb.net and used for non-commercial research; Spotify is a trademark of Spotify AB, which
is not affiliated with this project. Artist country data from MusicBrainz (CC0). Regional
growth figures from IFPI *Global Music Report 2026*.

**Rebecca Wu** — [Portfolio](https://reby0318.github.io) ·
[LinkedIn](https://www.linkedin.com/in/tingyun-wu/) ·
[GitHub](https://github.com/Reby0318)
