# No Global Charts
### Where Local Music Wins, Where It Doesn't, and What That Means for Release Strategy

**Author:** Rebecca Wu
**Date:** September 2026
**Repository:** https://github.com/Reby0318/global-repertoire-shift
**Data:** Spotify daily charts, 72 countries, 14,049 chart rows, 7,279 distinct tracks
**Tools:** Python (standard library only), Excel, Tableau

---

## Executive Summary

The recorded music industry talks about itself as a borderless business. Global release dates, global playlists, global campaigns. A single day's Spotify charts across 72 countries says the opposite.

**Matching tracks by Spotify track ID across every country chart, 81.4% of charting tracks appear in exactly one country. Only 57 tracks out of 7,279 — 0.78% — chart in twenty or more.**

More pointedly: **not one of the 72 markets is majority-supplied by globally shared repertoire.** The highest share anywhere is 28.0%, in Switzerland. Markets divide instead into two kinds:

- **Self-supplying** (28 markets) — most of what charts there charts nowhere else. Turkey (98.4%), Greece (97.6%), Nigeria (95.4%), Russia (92.8%), Vietnam (92.5%), Japan (90.9%).
- **Bloc-supplied** (32 markets) — little unique repertoire, but the shared repertoire is regional rather than worldwide, and usually tracks a language. El Salvador, Honduras and Nicaragua share Spanish-language repertoire across Latin America; the UK, Canada and Australia share Anglophone repertoire.

A further 12 sit between the two.

This reframes what "international strategy" means. A campaign that treats the world as one market is competing for a slice of repertoire that, in most countries, is a minority of what people actually play. **Global release strategy is five or six bloc strategies wearing one name.**

A second finding corroborates a companion study from entirely different data: **44% of chart slots worldwide are held by tracks charting for more than a year**, against 2.2% for tracks less than a week old. The songs that travel furthest are mostly catalog — the widest-reaching tracks in this snapshot are Justin Bieber's *Beauty And A Beat* (2012, 52 countries), Michael Jackson's *Billie Jean* (51) and The Police's *Every Breath You Take* (44).

---

## 1. Why This Question

[Signal vs. Noise](https://reby0318.github.io/music-market-intelligence/), the companion study, measured how the US demand signal degraded across 68 years of Billboard data. Its single biggest stated limitation was that the Hot 100 is a US chart, and says nothing about the markets actually driving industry growth — Latin America grew 17.1% in 2025, the Middle East and North Africa 15.2%, Sub-Saharan Africa 15.2% (IFPI, 2026).

This project addresses that limitation directly, with a different platform, a different geography and a different measure.

**Research question.** How much of what people listen to is local, how much is shared, and does the shape differ enough between markets to change how a release should be planned?

---

## 2. Data and Method

### 2.1 Source

| | |
|---|---|
| Data | Spotify daily chart, current snapshot, per country |
| Via | kworb.net, which mirrors Spotify's public country charts as plain HTML |
| Coverage | 75 countries collected, 72 analysed, plus the worldwide chart |
| Volume | 14,049 chart rows · 7,279 distinct tracks · 3,470 distinct artists |
| Access | Free, no account, no API key; robots.txt permits crawling |

Spotify retired its own public chart downloads and its charts site now requires a login, so a public mirror is the only free route to this data. Collection is rate-limited to one request at a time with a delay, and pages are cached so re-runs download nothing.

### 2.2 The measurement problem, and how it is solved

Measuring "local music" normally requires knowing where an artist is from. There is no free, reliable dataset of artist nationality, and inferring it from language misclassifies the many artists who record across languages and the many markets that share one.

So this project does not use nationality at all. It measures repertoire the way the charts themselves reveal it:

> **Repertoire breadth = the number of countries a track charts in.**

A track charting in one country is local repertoire, by revealed demand. A track charting in forty is international repertoire. The measure needs no metadata, and behaves identically across scripts, languages and alphabets.

**Matching is done on Spotify track ID, not title text.** Titles cannot be matched reliably across markets — scripts differ, translations differ, remix suffixes and punctuation differ. Every chart row carries the track's Spotify ID, so a song is recognised as the same song regardless of how it is written. One row in this dataset reads `甲乙丙丁 - 你我怎么两清`, which no title-matching approach would reconcile with anything.

### 2.3 Definitions

| Measure | Definition |
|---|---|
| **Local repertoire share** | % of a market's charting tracks that chart in no other market |
| **Bloc repertoire share** | % charting in 2–19 of the 72 markets |
| **Global repertoire share** | % charting in 20 or more |
| **Catalog share** | % of chart slots held by tracks charting over 365 days |
| **Market type** | Self-supplying (local ≥ 50%), Bloc-supplied (bloc ≥ 50%), else Mixed |

### 2.4 Inclusion rule

Most countries publish roughly 195 chart rows. Cyprus published 1, Luxembourg 23 and Malta 48 — partial charts whose percentages would not be comparable. Markets below a 100-row floor are excluded, leaving **72**. Breadth is computed over included markets only, so a partial chart cannot inflate a track's apparent reach.

---

## 3. Findings

### 3.1 The worldwide hit barely exists

| Reach | Tracks | Share |
|---|---|---|
| 1 country only | 5,925 | **81.4%** |
| 2–5 countries | 963 | 13.2% |
| 6–19 countries | 334 | 4.6% |
| 20+ countries | **57** | **0.78%** |

Out of 7,279 tracks charting somewhere in the world on a single day, fifty-seven reach twenty markets. The widest reach achieved by any track is 52 of 72.

### 3.2 No market runs on global repertoire

Not one of the 72 markets draws a majority of its charting tracks from music that charts in 20+ countries. The maximum is **28.0% (Switzerland)**; the median market is far below that.

Market types:

| Type | Markets | Meaning |
|---|---|---|
| Self-supplying | 28 | Majority of chart is repertoire that charts nowhere else |
| Bloc-supplied | 32 | Majority is shared with a handful of neighbours |
| Mixed | 12 | Neither exceeds half |

### 3.3 The most self-supplying markets

| Market | Local repertoire share | Catalog share |
|---|---|---|
| Turkey | 98.4% | 28.2% |
| Greece | 97.6% | 15.0% |
| Nigeria | 95.4% | 38.3% |
| Russia | 92.8% | 23.2% |
| Vietnam | 92.5% | 54.3% |
| Morocco | 92.2% | 37.8% |
| Japan | 90.9% | 66.7% |
| Thailand | 90.7% | 49.0% |
| Egypt | 87.0% | 41.3% |
| Finland | 85.3% | 22.8% |

In Turkey and Greece, international repertoire is essentially absent from the chart. A worldwide campaign buys close to nothing in those markets.

### 3.4 "Import-dependent" usually means bloc-integrated, not open

The markets with the least unique repertoire look, at first glance, like the most internationally open:

| Market | Local | Bloc | Global |
|---|---|---|---|
| Australia | 1.5% | 76% | 23% |
| El Salvador | 1.5% | 93% | 5% |
| Honduras | 2.6% | 92% | 5% |
| United Kingdom | 3.1% | 72% | 25% |
| Canada | 3.6% | 73% | 23% |

But the bloc column tells the real story. El Salvador charts almost nothing unique — yet only 5% of its chart is globally shared. Its repertoire is **Spanish-language repertoire circulating across Latin America**. Australia and the UK look international mostly because the Anglophone bloc is the one doing the exporting.

**Low local share does not mean an open market. It means an integrated bloc.** This is the single most important nuance in the analysis, and the reason a nationality-based measure would have been misleading rather than merely unavailable.

### 3.5 By region

| Region | Markets | Local only | Bloc-shared | Catalog |
|---|---|---|---|---|
| Sub-Saharan Africa | 2 | 89.9% | — | 31.9% |
| Middle East & N. Africa | 5 | 62.8% | — | 40.0% |
| Asia | 13 | 61.2% | — | 52.8% |
| Europe | 30 | 49.3% | — | 35.9% |
| Latin America | 18 | 18.2% | — | 51.7% |
| USA & Canada | 2 | 6.0% | — | 45.8% |
| Australasia | 2 | 4.3% | — | 53.5% |

Regions follow IFPI's Global Music Report groupings so these can be read against published growth figures. The fastest-growing regions in 2025 — Latin America, MENA, Sub-Saharan Africa — are also the ones least served by globally shared repertoire. Growth is arriving in markets that supply themselves or their bloc.

### 3.6 What travels is old

Across all 72 markets, **44.0% of chart slots are held by tracks charting more than a year**, and only **2.2%** by tracks less than a week old.

The eight widest-reaching tracks in the snapshot:

| Track | Artist | Countries |
|---|---|---|
| Beauty And A Beat | Justin Bieber | 52 |
| Billie Jean | Michael Jackson | 51 |
| Every Breath You Take | The Police | 44 |
| Love Me Not | Ravyn Lenae | 43 |
| Loser | Tame Impala | 43 |

Three of the top five are catalog recordings, two of them from the 1980s. Tracks charting in 6–19 countries have the *oldest* median tenure of any breadth band, at 412 days.

**This corroborates the companion study from entirely different data.** Signal vs. Noise found catalog crowding new music off the US chart and flagged its US-only scope as its main weakness. The same pattern appears here across 72 countries, on a different platform, using a different measure. It is not a US phenomenon.

---

## 4. What This Means Commercially

**For labels and distributors.** A global release plan is not one plan. In self-supplying markets — Turkey, Greece, Japan, Vietnam, Nigeria — international priority releases compete for a sliver of chart space, and local A&R and local licensing do the work instead. In bloc markets, the right unit of planning is the bloc, not the country: a Spanish-language campaign covers eighteen Latin American markets more efficiently than eighteen country plans.

**For streaming platforms.** Editorial and algorithmic strategy built on a global-hits assumption under-serves the majority of markets. The growth regions are precisely those where global repertoire matters least.

**For artists and managers.** "Going global" is not one goal. Entering the Anglophone bloc, the Spanish-language bloc or the Japanese market are three different problems with different economics. Breadth data tells you which bloc a record is actually travelling in.

**For catalog owners.** Catalog is the repertoire that crosses borders. If 44% of chart slots worldwide are held by music over a year old, and the widest-reaching tracks are from 1983 and 2012, then catalog is not a legacy asset — it is the current international product.

---

## 5. Limitations

1. **This is one day.** A structural snapshot, not a trend. It shows how the market is arranged, not where it is heading. Repeated collection would turn it into a time series; that is the obvious next step and the pipeline already caches by date.
2. **Spotify is not the world.** It is absent from China, serves Russia differently, and in several African and Asian markets YouTube carries far more listening. Those markets are under-represented.
3. **"Local" is behavioural, not national.** It means "charts nowhere else." A British artist charting only in Japan counts here as Japanese local repertoire.
4. **Chart depth varies**, and three partial charts were excluded at a 100-row floor.
5. **Days on chart is a proxy for age**, not a release date. A re-entering catalog track understates its true age.
6. **Breadth thresholds are conventions.** 20+ countries for "global" is a defensible choice, not a natural boundary; the headline that no market is majority-global holds at any threshold above about 12.

---

## 6. Sources

- Spotify country charts via kworb.net — https://kworb.net/spotify/
- IFPI, *Global Music Report 2026* — https://www.ifpi.org/global-music-report-2026-global-recorded-music-revenues-grow-6-4-as-record-companies-drive-innovation/
- Luminate, *2025 Year-End Music Report* — https://luminatedata.com/reports/yearend-music-industry-report-2025/
- Companion study: *Signal vs. Noise* — https://reby0318.github.io/music-market-intelligence/

---

*All figures are reproducible by running the four scripts in `/scripts`. Analysis code and cleaned data: `github.com/Reby0318/global-repertoire-shift`.*
