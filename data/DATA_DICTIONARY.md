# Data Dictionary

Every field the pipeline produces, what it means, and how it was derived.

---

## Source

| | |
|---|---|
| **Dataset** | Spotify daily Top 200, by country |
| **Publisher of the pages read** | kworb.net (`/spotify/country/<cc>_daily.html`) |
| **Retrieved from** | Internet Archive Wayback Machine |
| **Coverage** | 76 Spotify chart countries, sampled one chart day per month, January 2018 onward |
| **Cost / access** | Free, public, no account, no API key |
| **Reproducible** | Yes — every capture is addressable at a permanent `web.archive.org/web/<timestamp>id_/…` URL, so any figure here can be traced back to the exact page it came from |

### Why this source

Spotify closed its public chart downloads in 2021 and its current charts site
requires a logged-in session, so there is no longer a direct free feed of
historical country charts. kworb.net has published the daily Top 200 for every
Spotify chart market since 2017, and the Internet Archive has been crawling
those pages throughout. Reading kworb's pages back out of the Archive
reconstructs the charts as they stood on each date, with no account, no
scraping of a live site, and an independently checkable URL behind every row.

### What one raw page contains

One country's Top 200 for one day: rank, rank movement, credited artists and
track (each carrying its Spotify ID), days on chart, peak position, that day's
streams, and cumulative streams. Two page layouts appear over the period —
kworb inserted a rolling seven-day pair of columns in 2023 — so the parser
locates columns by header text rather than by position.

---

## `chart_slots.csv` — the panel

One row per chart slot: country × chart day × rank. This is the base table;
everything else is derived from it. Not committed to Git (about 90 MB);
regenerate with `python3 scripts/02_clean_data.py`.

| Column | Description |
|---|---|
| `country_code` | ISO 3166-1 alpha-2, lower case. `global` marks Spotify's aggregate chart |
| `market` | Country name |
| `region` | IFPI Global Music Report reporting region |
| `is_aggregate` | `1` for the global chart, `0` for a real market. Aggregate rows are excluded from every analysis |
| `chart_date` | The chart date printed on the page, not the Archive's crawl date |
| `chart_month` | `YYYY-MM`, the unit of the time series |
| `rank` | 1–200 |
| `track_id` | Spotify track ID — the join key across markets |
| `track_title` | Track title as credited |
| `artist_id` | Spotify ID of the **lead** artist |
| `artist` | Lead artist name |
| `n_credited_artists` | Lead plus featured credits |
| `days_on_chart` | Days this track has spent on this country's chart |
| `peak_rank` | Best position reached in this market |
| `streams` | Streams on that chart day in that market |
| `total_streams` | Cumulative streams in that market to date |

### Cleaning decisions

1. Columns are located by header text, because the page layout changed in 2023.
2. The chart date comes from the page's own title; the Archive's crawl time can
   lag the chart by hours or days.
3. Captures returning fewer than 190 of the 200 rows are dropped as truncated.
4. Where two captures cover the same country and chart date, the later capture
   wins — kworb backfills stream counts, so the later copy is more complete.
5. Ranks must be 1–200 and streams non-negative; failures are dropped and
   counted in `cleaning_log.txt`.
6. Artists are matched on Spotify ID, never on a spelling of a name.

---

## `markets.csv` — market reference

| Column | Description |
|---|---|
| `country_code`, `market`, `region` | As above |
| `is_aggregate` | `1` for the global chart |
| `language_bloc` | Pipe-separated chart languages this market shares with others (`Spanish`, `Portuguese`, `English`, `German`, `French`, `Arabic`, `Russian`, `Dutch`) |
| `chart_days` | Number of distinct chart days observed for this market |
| `chart_slots` | Rows contributed to the panel |

---

## `track_origins.csv` — where each track comes from

Nationality is not in the data, so origin is inferred from behaviour. For each
track, chart points are summed across every market it charted in:

```
points(track, market) = Σ over chart days of (201 − rank)
intensity             = points / chart days observed in that market
origin market         = the market with the highest intensity
```

Dividing by chart days matters: markets are observed a different number of
times, and without it a well-archived market would win on arithmetic alone.

| Column | Description |
|---|---|
| `track_id`, `track_title`, `artist`, `artist_id` | Identity |
| `origin_market_code`, `origin_market`, `origin_region` | Inferred home market |
| `markets_charted` | Number of markets whose Top 200 it reached |
| `reach_class` | `Single-market` (≤2 markets), `Regional` (3–15), `Global` (16+) |
| `home_concentration` | Share of the track's total chart points earned in its home market. Near 1.0 means a purely local record; near 0.1 means a record that travels |
| `chart_points`, `streams_observed` | Totals across all markets |

**Known bias.** A track made in a small market that shares a language with a
large one often peaks next door: Austrian records in Germany, Uruguayan records
in Argentina, Irish records in the UK. The origin rule books those as imports.
The size of this effect is measured two ways rather than assumed away — by the
language-bloc figures below, and by `04_validate_origins.py`, which checks the
rule against MusicBrainz.

**`reach_class` does not depend on the origin rule at all.** It counts markets
reached, which is directly observed. Headline trends are reported on both.

---

## `market_quarter_kpis.csv` — the time series

One row per market per quarter.

| Column | Description |
|---|---|
| `chart_days`, `chart_slots` | Observations behind the row. Quarters with fewer than 150 slots are dropped |
| `total_streams` | Charted streams that quarter — the market-size proxy |
| `local_share_slots` | Share of the 200 slots held by tracks whose origin is this market |
| `local_share_streams` | Same, weighted by streams. **The headline measure** |
| `local_share_top10` | Local share of the top 10 only — where the biggest money is |
| `bloc_local_share_streams` | Local share when a shared chart language counts as local |
| `single_market_share_streams` | Share of streams from tracks that reached ≤2 markets |
| `regional_share_streams` | Tracks that reached 3–15 markets |
| `global_share_streams` | Tracks that reached 16+ markets. **The origin-free headline** |
| `n_source_markets` | Distinct origin markets present on the chart |
| `effective_sources` | Perplexity of the origin mix: the number of equally-sized source markets that would give the same concentration. A chart split 50/50 between two markets scores 2.0 |
| `top_foreign_source`, `top_foreign_share` | Largest single import source and its share of streams |

---

## `market_summary.csv` — one row per market

| Column | Description |
|---|---|
| `months_observed`, `first_month`, `last_month` | Series extent. Markets with fewer than 24 months are excluded from trend claims |
| `local_share_first_year`, `local_share_latest_year` | Mean over the first and last 12 observed months |
| `change_pp` | Difference between them, in percentage points |
| `trend_pp_per_year` | OLS slope of `local_share_streams` on time, in percentage points per year |
| `trend_r2` | Fit of that trend. A high slope with a low r² is noise, not a trend |
| `bloc_local_share_latest_year`, `bloc_trend_pp_per_year` | The same under the language-bloc definition |
| `bloc_bias_pp` | Gap between bloc-local and local share. Large values flag markets where the origin rule is least reliable |
| `global_repertoire_share_latest_year`, `global_repertoire_first_year`, `global_repertoire_trend_pp_per_year`, `global_repertoire_trend_r2` | The origin-free version of the same story |
| `openness_latest_year` | `1 − local_share_latest_year` |
| `effective_sources_latest_year` | Average origin-mix perplexity over the last 12 months |
| `local_share_top10_latest_year` | Local share of the top 10 |
| `top_foreign_source` | Most common largest import source over the last 12 months |
| `avg_monthly_chart_streams` | Mean monthly charted streams — market size |
| `segment` | Position on the two axes a catalog buyer uses: how local the chart already is, and which way it is moving |

### Segments

| Segment | Local share | Trend |
|---|---|---|
| Closing | ≥ 50% | rising ≥ 1 pp/yr |
| Settled local | ≥ 50% | flat |
| Reopening | ≥ 50% | falling ≤ −1 pp/yr |
| Localising | < 50% | rising ≥ 1 pp/yr |
| Open | < 50% | flat |
| Opening | < 50% | falling ≤ −1 pp/yr |

---

## `repertoire_flow.csv` — origin → destination

Most recent 12 months. One row per (consuming market, origin market) pair
holding at least 0.1% of the consuming market's charted streams.

| Column | Description |
|---|---|
| `consuming_market_code`, `consuming_market`, `consuming_region` | Where the streams happened |
| `origin_market_code`, `origin_market`, `origin_region` | Where the repertoire came from |
| `is_domestic` | `1` when the two are the same market |
| `streams` | Charted streams on that corridor |
| `share_of_consuming_market` | That corridor's share of the consuming market's charted streams |

---

## `yearly_reach.csv`

IFPI region × year, for the 60 markets observed in every year compared. Produced by
`06_yearly_reach.py`.

| Column | Description |
|---|---|
| `markets` | Markets in the region that are in the panel |
| `share_16plus_within_year` | Share of streams to tracks that charted in 16+ panel markets that year |
| `share_16plus_all_time` | The same streams, using every market the track ever reached |

---

## `region_quarter_kpis.csv`

IFPI region × quarter, stream-weighted across the markets in the region.
Regions with fewer than two markets reporting in a quarter are dropped.

---

## `origin_validation.csv` — does the origin rule hold up?

Produced by `04_validate_origins.py`. The top 1,000 charted artists are matched
to MusicBrainz **by Spotify artist ID**, through MusicBrainz's stored Spotify
URL relationship — never by name, which would fail on precisely the regional
acts this project is about.

| Column | Description |
|---|---|
| `artist`, `artist_id`, `chart_points`, `reach_class` | The artist as the panel sees them |
| `inferred_origin_code`, `inferred_origin`, `inferred_region` | What the rule says |
| `musicbrainz_country`, `musicbrainz_name` | What MusicBrainz records |
| `status` | `ok`, `no country on record`, `no musicbrainz link`, `not found` |
| `exact_match` | Inferred market equals MusicBrainz country |
| `bloc_match` | The two share a chart language |
| `region_match` | The two sit in the same IFPI region |
| `in_chart_panel` | The MusicBrainz country is itself a Spotify chart market. Artists from countries with no Spotify chart cannot match exactly by construction, and are reported separately |

---

## Units, and what this data is not

- **Streams are charted streams only** — the Top 200 of each market, not the
  whole market. Rising local share means local repertoire is taking the top of
  the chart; it is not a claim about total market revenue.
- **Rank is relative demand**, comparable across markets of very different
  size. Stream counts are not: a US chart slot is worth many times a Maltese one.
  Every cross-market figure is therefore a share, never a raw stream count.
- **One chart day per month.** A sample, not a census. Daily charts move
  slowly enough at the aggregate level that a monthly sample tracks the trend,
  but a single viral day can move a single month's reading for a small market.
- **The `global` chart is never treated as a market.** It is an aggregate of
  the others and would double-count.
