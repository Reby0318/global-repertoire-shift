# Global Repertoire Shift
## Where local music is winning, and what that means for catalog strategy

**Rebecca Wu** · September 2026

---

## Abstract

The recorded music industry's growth has moved outside the markets it was built to serve.
Latin America grew 17.1% in 2025; the Middle East and North Africa (MENA) and Sub-Saharan
Africa each grew 15.2%. Yet the industry's working picture of what those markets listen to still rests
on charts and metrics designed for the United States and Western Europe.

This paper measures the thing that actually decides catalog value in a growth market: how
much of its chart is its own music, and which way that is moving. It uses Spotify's daily
Top 200 for 74 markets (72 with enough history for a trend), sampled one chart day a month
and grouped into quarters from 2019Q1 to 2026Q3 — **886,825 chart slots,
84,498 tracks, 18,557 artists** — read out of the Internet Archive.

Local repertoire share is rising in **55 of 72 markets** (45 with r² of 0.3 or more), at a median of **+2.0 percentage
points a year**. The number of markets where local repertoire holds a majority of charted
streams has risen from **18 to 32**. Latin America moved from 34.7% to 68.3%, Asia from
45.3% to 76.9%, MENA from 55.4% to 85.4% (since 2021Q4), Sub-Saharan Africa from 71.1%
to 92.8% (since 2023Q1).

A second measure, which uses no assumption about where music comes from, points the same
way and is the more striking result: the share of charted streams going to tracks that
reach sixteen or more markets has fallen in **every region measured** — Latin America 51.8%
to 19.7%, Asia 38.6% to 8.4%, MENA 38.0% to 9.5% (since 2021Q4), Sub-Saharan
Africa 23.6% to 3.6% (since 2023Q1). In the
United States and Canada it falls from 80.3% to 63.2% at fixed chart depth. The fall holds in
all six testable regions when reach is counted within each year, which gives older tracks no
head start.

**The globally-travelling hit is losing share everywhere, including in the market that
makes most of them.** In 2026Q3, **81.2% of charting tracks appear in exactly one country's
Top 200**, and only 80 tracks in the world reached twenty markets or more — down from 107 in
2019, while the number of tracks charting anywhere more than doubled.

---

## 1. The question worth asking

Global recorded music revenue grew 6.4% to US$31.7 billion in 2025 — an eleventh
consecutive year of growth (IFPI, *Global Music Report 2026*). The regional composition of
that growth is the part worth reading twice:

| Region | 2025 revenue growth |
|---|---|
| Latin America | +17.1% |
| Middle East & North Africa | +15.2% |
| Sub-Saharan Africa | +15.2% |
| **Global** | **+6.4%** |

Growth has moved decisively outside the industry's traditional markets. That reframes the
catalog question. A recording's value is no longer set only by how it performs at home; it
is set by whether it can travel into the markets that are actually growing — and whether
those markets still have room for repertoire from somewhere else.

Those are different questions, and a revenue growth rate answers neither. A market whose
chart is 90% local and still climbing is closed to outside catalog whatever its growth rate
says. A market whose chart is 40% local and flat is an open shelf. The two call for
opposite strategies.

**So: how fast is local repertoire taking each market's chart, and where does that leave an
opening?**

This paper is the geographic counterpart to *Signal vs. Noise* (Wu, 2026), which measured
how early commercial signals stopped predicting durable demand, using 68 years of the
Billboard Hot 100. That paper's stated limitation was that the Hot 100 is a US chart and
says nothing about the markets now driving the industry's growth. This is that gap,
measured.

### Earlier research

Earlier work found the same direction in smaller samples: Page and Dalla Riva (2023) documented rising domestic shares in ten European markets, and WIPO economists found mixed national trends in iTunes downloads across 17 countries (2013–2022). Over a longer period, Ferreira and Waldfogel (2013) found that the domestic share of music consumption had risen since the 1980s across 22 countries. Bello and Garcia (2021) found that Spotify charts in 39 countries grew more different from one another after 2017. This project adds 72 markets over seven years, chart data rebuilt from a public archive, and an origin rule tested against MusicBrainz.

---

## 2. Method

### 2.1 Data

Spotify's daily Top 200 for 74 markets (72 with enough history for a trend; Malta and Russia
have too few quarters), sampled one chart day per month and aggregated to quarters, 2019Q1
to 2026Q3. In November 2021 Spotify relaunched its charts site. The weekly Top 50 stayed
open to everyone, but the full Top 200 needs a free Spotify login, so there is no longer an
open feed of historical country charts. kworb.net has published the daily Top 200 for every Spotify
chart market since 2017, and the Internet Archive has been crawling those pages throughout.
This project reads them back out of the Archive: free, public, no account, no API key, and
every row traceable to a permanent `web.archive.org` URL that anyone can open and check.

A five-script Python pipeline using **only the standard library** downloads, parses,
validates, measures and publishes the whole thing.

**Why quarterly.** The Archive did not crawl every country in the same month. A monthly
panel swings between 15 and 63 markets, so any cross-market average is really an average
over whichever markets happened to be captured that month. Quarterly, coverage is 60–72 of
72 markets. Six quarters that fell below 50 markets are dropped, leaving 28.

### 2.2 Defining local repertoire

Nationality is not in the data. Spotify's charts carry no country of origin, and
artist-nationality lookups cover famous acts well and regional acts badly — exactly
backwards for this question.

So origin is inferred from behaviour:

```
points(track, market)     = Σ over chart days of (201 − rank)
intensity(track, market)  = points ÷ chart days that market contributed
                            WHILE THAT TRACK WAS CHARTING
origin market             = the artist's strongest market, pooling all their tracks
```

Two details in that definition are doing real work, and both were added after the first
version of the analysis produced a wrong answer.

**The denominator is the track's own active window,** not the market's chart days over the
whole study period. With the whole-period denominator, a market the Archive captured 40
times looked roughly twice as intense as one it captured 76 times, for every short-lived
track.

**Pooling is at artist level, not track level.** A Brazilian act's one crossover single that
peaked in Portugal is still Brazilian repertoire, and five tracks' worth of evidence is far
steadier than one. The two rules agree on 85% of tracks; where they differ, the artist-level
rule is the one used.

### 2.3 Repertoire with no home, and why the floor exists

An artist is given a home market only if that market holds at least **20%** of their chart
intensity. Below that, their repertoire is classed **global**: it belongs to no single
market.

This is not a technicality. Bad Bunny is Puerto Rican. Puerto Rico has no Spotify chart.
His chart points spread almost evenly across eighteen Spanish-language markets, and his
largest single market — Honduras — holds **8.4%** of them. Forcing an argmax on that
assigned the largest Latin catalog in the world to Honduras, which then appeared as a major
exporter, and made *Italy's largest import source Honduras*. Every table downstream
inherited it.

Under the floor, **9.0% of tracks** are global repertoire. A chart slot is therefore one of
three things: **local** (origin is this market), **imported** (origin is another market), or
**global** (no single origin).

### 2.4 Three measures, one of which cannot be wrong about origin

| Measure | What it answers | Uses the origin rule? |
|---|---|---|
| Local share of charted streams | How much of what a market plays is its own | Yes |
| Local share of the top 50 | The same at fixed chart depth | Yes |
| **Repertoire reach mix** | Share of streams going to tracks that charted in 1–2, 3–15 or 16+ markets | **No** |

The third is the control. Reach counts markets a track actually reached — directly
observed, and incapable of being wrong about where a track came from. It does favour older
tracks, which have had longer to spread; §3.3 corrects for that.

### 2.5 Validation

The top 1,000 charted artists were matched to MusicBrainz **by Spotify artist ID**, through
MusicBrainz's stored Spotify URL relationship — never by name, which fails on precisely the
regional acts this project is about. 847 resolved to a country that is itself a chart market.

| Artist group | n | Exact | Same chart language | Same region |
|---|---|---|---|---|
| **Rule places them** | 533 | **83.3%** | **91.9%** | 93.8% |
| Charted in 1–2 markets only | 298 | 98.7% | 99.0% | 99.7% |
| Charted in 3–15 markets | 192 | 59.4% | 78.1% | 84.9% |
| Below the floor (global repertoire) | 314 | 22.3% | 46.8% | 46.5% |

**The test changed what gets published.** An earlier draft reported local share as a band,
whose upper bound credited each market with the global repertoire whose strongest market it
was — a reading that would have rescued the United States and the United Kingdom from
looking like minor sources of their own music. At 22.3% agreement, that strongest market is
close to noise. The upper bound is retained in the data as a diagnostic and is quoted
nowhere. Every local-share figure in this paper is the strict measure, computed from
repertoire the rule could actually place — the 83%-accurate part.

The disagreement table shows the residual bias precisely: Canada → United States (20
artists), Malta → United States (13), Singapore → United States (12), Ireland → United
Kingdom (11), New Zealand → United States (10). Small markets that share a language with a
large one absorb its repertoire, and a "strongest market" rule books it locally.

---

## 3. Findings

### 3.1 Every growth region has localised, and fast

Stream-weighted across the markets in each IFPI reporting region:

| Region | 2019Q1, unless noted | 2026Q3 | Change |
|---|---|---|---|
| Latin America | 34.7% | **68.3%** | +33.6 pp |
| Asia | 45.3% | **76.9%** | +31.6 pp |
| Middle East & North Africa | 55.4% (2021Q4) | **85.4%** | +30.0 pp |
| Sub-Saharan Africa | 71.1% (2023Q1) | **92.8%** | +21.6 pp |
| Europe | 46.3% | **60.6%** | +14.3 pp |
| USA & Canada | 15.2% | 16.7% | +1.5 pp |
| Australasia | 8.3% | 5.1% | −3.2 pp |

The Middle East & North Africa starts in 2021Q4 and Sub-Saharan Africa in 2023Q1, the first quarters with at least two markets reporting, so their changes cover fewer years.

The three fastest-growing regions in the industry's revenue tables are three of the four
fastest-localising regions in its charts.

### 3.2 The fastest markets move faster than a licensing term

Local share is rising in **55 of 72 markets**, 45 of them with a reasonably clear trend (r² of
0.3 or more), median **+2.0 pp/year**. Markets where local
repertoire holds a majority of charted streams have gone from **18 to 32**.

| Market | Then | Now | pp/year | r² |
|---|---|---|---|---|
| South Africa | 37.3% | 84.9% | +11.67 | 0.87 |
| Romania | 14.1% | 79.0% | +9.83 | 0.85 |
| Mexico | 19.7% | 73.2% | +9.71 | 0.89 |
| Hungary | 16.6% | 73.7% | +8.74 | 0.81 |
| Bulgaria | 21.2% | 75.2% | +8.41 | 0.90 |
| Greece | 45.4% | 95.6% | +7.46 | 0.77 |
| Vietnam | 33.1% | 88.7% | +7.30 | 0.80 |
| Dominican Republic | 12.1% | 48.8% | +6.31 | 0.90 |
| South Korea | 48.2% | 69.2% | +5.59 | 0.81 |

At these slopes several markets cross from import-led to local-majority inside a normal
three-year licensing term.

Moving the other way, and much more slowly: Germany (−2.24 pp/yr), the United Kingdom
(−2.01), the Netherlands (−1.54), Austria (−1.28), the United States (−0.94).

### 3.3 The result that needs no origin rule

Classify each track only by how many markets' charts it ever reached. Share of charted
streams going to tracks that reached **16 or more markets**:

| Region | 2019Q1, unless noted | 2026Q3 | At fixed top-50 depth |
|---|---|---|---|
| Latin America | 51.8% | **19.7%** | 65.9% → 19.3% |
| Asia | 38.6% | **8.4%** | 45.2% → 7.1% |
| Middle East & North Africa | 38.0% (2021Q4) | **9.5%** | 41.9% → 7.5% |
| Sub-Saharan Africa | 23.6% (2023Q1) | **3.6%** | 20.8% → 1.4% |
| Europe | 41.3% | **27.7%** | 44.4% → 26.9% |
| USA & Canada | 57.4% | 55.9% | **80.3% → 63.2%** |
| Australasia | 71.2% | 62.5% | 89.2% → 80.2% |

Origin is never used to compute this. It falls in every region, and it falls in the United
States and Canada too once chart depth is held fixed.

The table above counts every market a track *ever* reached, so newer tracks have had less time to spread. A fairer test counts reach **within each calendar year**, using only the 60 markets observed in every year compared. The fall holds in all six regions that can be tested (no Sub-Saharan African market has data for every year):

| Region | 2019 | 2026 |
|---|---|---|
| Middle East & North Africa | 47.7% | **15.3%** |
| Latin America | 46.1% | **18.5%** |
| Asia | 35.5% | **7.7%** |
| Europe | 38.8% | **28.3%** |
| Australasia | 71.3% | **54.1%** |
| USA & Canada | 60.1% | **47.4%** |

### 3.4 It is not chart deepening

Spotify lists only tracks above a stream floor, so a growing market's Top 200 fills out over
time, and a fuller chart mechanically holds more niche local music. This is the obvious
confound and it does not hold:

- Median chart depth across the panel is **200 then and 200 now**; only 8 of 72 markets
  deepened materially.
- The localising trend is **stronger** at fixed top-50 depth: median +2.42 pp/yr against
  +2.03 on the full chart.
- **53 of 72 markets rise on both measures**; the signs disagree in 4.

### 3.5 There is barely a global chart left

A cross-section of the panel makes the same point without any time series at all. Take one
quarter, count the distinct tracks charting anywhere in it, and ask how many markets each
one reached:

| Quarter | Charting tracks | Reached exactly 1 market | Reached 20+ markets | Streams to 1-market tracks | Streams to 20+-market tracks |
|---|---|---|---|---|---|
| 2019Q1 | 3,685 | 75.4% | 107 | 25.6% | 37.9% |
| 2022Q1 | 7,570 | 77.3% | 98 | 33.0% | 20.7% |
| 2026Q3 | 8,847 | **81.2%** | **80** | **42.9%** | **15.0%** |

Four charting tracks in five now appear in exactly one country's Top 200, and that fraction
has risen. In absolute terms the genuinely transnational catalog has *shrunk* — 107 tracks
reached twenty or more markets in 2019Q1, 80 in 2026Q3 — while the number of tracks charting
somewhere more than doubled.

The stream columns are the commercially relevant ones. Music that charts in a single market
has gone from a quarter of charted streams to well over two fifths. Music that crosses twenty
borders has gone from 37.9% to 15.0%.

### 3.6 The corridors validate the method

Nothing in the method knows about borders, languages or diasporas. These corridors fall out
of chart behaviour alone, as a share of the consuming market's charted streams over the
latest four quarters:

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
| Indonesia → Malaysia | 16.2% |
| Germany → Austria | 12.6% |

That an unsupervised behavioural rule reproduces the routes an industry person would name
is the strongest single check on it, and it is independent of the MusicBrainz test.

---

## 4. What this means for catalog strategy

### 4.1 Low local share is not the same as an open market

Rank markets by how little of their own chart they hold and two very different situations
land in the same bucket. Separating them takes one more number: the **effective number of
source markets** — the count of equally-sized suppliers that would give the same import
concentration.

**Captured markets** — a quarter or more of the chart is imported, and it comes from
essentially one place:

| Market | Local | Imported | Effective sources | Largest source |
|---|---|---|---|---|
| Pakistan | 69.8% | 27.5% | **1.1** | India |
| Ukraine | 48.8% | 31.1% | **2.3** | Belarus |
| Guatemala | 4.7% | 62.1% | **2.4** | Mexico |
| Luxembourg | 6.3% | 27.6% | 3.4 | France |
| Nicaragua | 5.3% | 42.4% | 4.2 | Mexico |
| Honduras | 1.0% | 42.8% | 4.3 | Mexico |
| El Salvador | 0.2% | 38.8% | 4.3 | Mexico |
| Uruguay | 36.8% | 28.7% | 4.7 | Argentina |

Pakistan and Ukraine sit here for a different reason from the Central American markets.
Their charts are mostly their own, but what they do import is effectively single-sourced —
India and Belarus respectively. A market can be simultaneously closed to the world and
open to exactly one neighbour.

**Contestable shelves** — low local share, many suppliers:

| Market | Local | Effective sources | Trend |
|---|---|---|---|
| Latvia | 24.6% | 12.7 | +2.6 pp/yr |
| Germany | 29.6% | 12.0 | −2.2 pp/yr |
| Switzerland | 2.4% | 11.3 | −0.1 pp/yr |
| Paraguay | 11.4% | 11.2 | +1.2 pp/yr |
| Peru | 7.2% | 10.6 | +0.4 pp/yr |
| New Zealand | 14.0% | 9.6 | −0.6 pp/yr |
| Chile | 32.2% | 9.5 | +4.8 pp/yr |

Guatemala's chart is half Mexican. Competing there means competing against a neighbour's
entire repertoire on its own linguistic ground — a different and much harder proposition
than the local-share column suggests. Germany imports from a genuinely wide field, and
catalog from outside competes on its merits.

### 4.2 Three recommendations

**1. Price the trend, not the level.** A market at 40% local and gaining nine points a year
is a different asset from one at 40% and flat. On the observed slopes, several markets cross
from import-led to local-majority inside a standard licensing term. Of 72 markets, 28 are
already local-majority and still rising; 19 are import-led but localising fast. Only 17 are
import-led and stable.

**2. Read import share and source concentration together.** Either one alone puts Guatemala
and Germany in the same bucket, and they are not remotely the same opportunity.

**3. Stop underwriting on global reach.** The share of charted streams going to music that
travels to sixteen or more markets has fallen in every region measured, including the United
States at fixed chart depth. A valuation that assumes a recording earns by crossing borders
is pricing a mechanism that is shrinking.

---

## 5. Limitations

**The origin rule books small-market repertoire to its larger neighbour.** Austrian records
peak in Germany, Uruguayan records in Argentina, Irish records in the UK. The MusicBrainz
disagreement table quantifies this exactly, and every table carries a language-bloc figure
alongside the strict one so the markets whose numbers deserve most caution are named rather
than hidden. The largest gaps are in Central America: Guatemala (+61.9 pp between local and
bloc-local), Honduras (+42.3), Nicaragua (+41.7), El Salvador (+38.3).

**Artists from countries with no Spotify chart cannot be booked home.** A Ghanaian act
charting in Nigeria reads as Nigerian repertoire. These are statements about repertoire
*markets*, not nationalities.

**Charted streams are not market revenue.** Everything here is the Top 200 of each market.
Rising local share means local repertoire is taking the top of the chart, not that it is
taking the revenue.

**One chart day per month is a sample, not a census.** Trends are reported as fitted slopes
with their r², and a steep slope with a weak fit is treated as noise rather than a finding.

**Coverage is uneven and the panel is not perfectly balanced.** Six thin quarters are
dropped, markets with fewer than twelve observed quarters carry no trend, and chart-point
intensities are divided by observed chart days for the same reason.

**Streams are not comparable across borders.** A US chart slot is worth many times a
Maltese one. Every cross-market figure here is a share; no raw stream count is compared
across markets.

---

## References

- Bello, P. and Garcia, D. (2021). Cultural Divergence in popular music: the increasing diversity of music consumption on Spotify across countries. Humanities and Social Sciences Communications, 8. https://doi.org/10.1057/s41599-021-00855-1
- Ferreira, F. and Waldfogel, J. (2013). Pop Internationalism: Has Half a Century of World Music Trade Displaced Local Culture? The Economic Journal, 123(569), 634–664.
- IFPI, *Global Music Report 2026* press release (18 Mar 2026). Regional revenue growth figures. https://www.ifpi.org/global-music-report-2026-global-recorded-music-revenues-grow-6-4-as-record-companies-drive-innovation/
- Spotify for Artists, "Celebrating artist success with Spotify Charts" (Nov 2021). Charts relaunch and login requirement. https://artists.spotify.com/en/blog/celebrating-artist-success-with-spotify-charts
- kworb.net, Spotify country charts, 2017–present. Retrieved via the Internet Archive
  Wayback Machine.
- Page, W. and Dalla Riva, C. (2023). *'Glocalisation' of Music Streaming within and across
  Europe.* LSE European Institute, EIQ Paper 182.
- WIPO (2025, April 17). *The Sound of Diversity: How Local Music is Reshaping the Charts.*
  Creative Industries Insights Series.
- MusicBrainz, artist country data (CC0), accessed through the MusicBrainz Web Service by
  Spotify artist URL relationship.
- Wu, R. (2026). *Signal vs. Noise: Quantifying the Discovery Bottleneck in the Streaming
  Era.* https://github.com/Reby0318/music-market-intelligence

---

## Reproducibility

Every figure in this paper is produced by a six-script Python pipeline using only the
standard library, from sources that are free and need no account:

```bash
python3 scripts/01_download_data.py      # read the charts out of the Internet Archive
python3 scripts/02_clean_data.py         # parse + validate  -> the chart-slot panel
python3 scripts/03_build_kpis.py         # build the analysis tables
python3 scripts/04_validate_origins.py   # check the origin rule against MusicBrainz
python3 scripts/05_build_site.py         # regenerate the project site from the data
python3 scripts/06_yearly_reach.py       # the within-year reach test
```

Code and data: https://github.com/Reby0318/global-repertoire-shift
