# 01 · Data sources

Every source below was either **tested live on 2026-12-23** (marked ✅) or is **documented but not yet tested** (marked ⏳). Nothing here is assumed to work until a milestone's integration test proves it.

## US market signals

| Source | What it gives us | Access | Limits / terms | Status |
|---|---|---|---|---|
| **GitHub REST Search API** | Repos created in a date window, sorted by stars. Our main "what's rising" feed. | Free, token via `gh` / PAT | Search: 30 req/min authenticated, 10/min anonymous. Max 1,000 results per query, so we slice by date range. General REST: 5,000 req/h. ([docs](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)) | ✅ Query `created:>2026-11-23 stars:>200` returned 1,711 repos. |
| **GitHub GraphQL API** | Daily snapshot of stars, forks, open issues and latest release for every tracked repo, 100 repos per query. | Free, same token | Point-based limit (5,000 points/h). | ✅ Used by the daily job since M1: 500 repos in 5 requests. |
| **Our own daily snapshots** | Star *velocity* and anomaly detection (today's gain vs the repo's own 14-day baseline). | Built by us | Needs ~2 weeks of history before anomaly scores mean anything. | Design decision, see below. |
| **GH Archive** | Hourly dump of all public GitHub events. Backfill for star history. | Free download (`data.gharchive.org`) | ~4–5 MB per hour compressed, so a month is ~3.5 GB. Only for one-off backfills. | ✅ File for 2026-12-20 15:00 returned 200 (4.6 MB). |
| **Hacker News (Algolia API)** | "Show HN" launches with points, i.e. products real people reacted to. | Free, no key | Fair use, no published hard limit. | ✅ Show HN with >300 points returned real launches. |
| **Y Combinator directory** (community mirror `yc-oss.github.io/api`) | Every YC company: one-liner, industry, location, batch, website, team size. | Free JSON (11 MB) | **Unofficial** scrape of YC's public directory. Fine for research, credit the source. | ✅ 6,423 companies, 854 from 2026 batches, 483 of those are B2B. |
| **Product Hunt API v2** | Daily launches, upvotes. | OAuth token | **Not allowed for commercial use** without written permission ([docs](https://www.producthunt.com/v2/docs)). | ⏳ Optional. Only if we get permission. |
| **SEC EDGAR** | Real revenue numbers for *public* US SaaS companies (benchmarks). | Free, needs a User-Agent | 10 req/s. | ⏳ Optional, M5. |
| ~~OSS Insight trending API~~ | Was the easy "trending repos" API. | — | **Shut down 2026-12-04** (HTTP 410). | ❌ Don't use. This is why we build our own snapshots. |

**Why our own snapshots:** GitHub has no official "trending" API, and the third-party one just died. Snapshotting tracked repos once a day is cheap (a few hundred GraphQL calls) and gives us data we control. It's also a stronger portfolio story: "I built the time series myself."

**Note:** the REST endpoint for star timestamps (`/stargazers` with `star+json`) returned 404 in my tests, even for `facebook/react`. I'm not designing anything around it.

## Baltic market data

| Source | What it gives us | Access | Status |
|---|---|---|---|
| **Eurostat API** (dataset `sbs_ovw_act`) | Number of enterprises per country per NACE sector. This turns "who do I sell to?" into a real count. | Free JSON, no key | ✅ Latvia, NACE section M (professional services): 20,072 (2022), 19,743 (2023), 20,526 (2024). |
| **Eurostat API** (dataset `tec00114`) | GDP per capita in PPS (EU = 100), our purchasing-power input for EUR pricing. | Free | ✅ 2025: **Latvia 70, Estonia 81, Lithuania 87**. |
| **Latvia, Uzņēmumu reģistrs open data** (data.gov.lv) | Every registered company, updated daily, CSV/XLSX: registration number, name, legal form, registration/termination dates, address. Use: checking whether a named competitor exists, and address lists for door-to-door visits (M5/M6). | Free download | ✅ Checked 2026-12-23: licence **CC0**. **No activity (NACE) codes**, so it can't count firms per sector; Eurostat does that. ([ur.gov.lv](https://ur.gov.lv/en/specialized-information/open-data)) |
| **Estonia, e-Business Register open data** | 8 datasets, XML/JSON, daily. Free since Oct 2022. | Free after accepting terms | ⏳ ([avaandmed.ariregister.rik.ee](https://avaandmed.ariregister.rik.ee/en/downloading-open-data)) |
| **Lithuania, Registrų centras open data** | Legal entities register datasets. | Free | ⏳ Licence and field list still to check. |

## AI research layer

| Item | Value | Status |
|---|---|---|
| Model | Claude Opus 5.5 (`claude-opus-5-5`): $4 / $20 per million input / output tokens | From Anthropic's current model table |
| Web search tool | $10 per 1,000 searches + tokens ([pricing](https://docs.claude.com/en/docs/about-claude/pricing)) | Documented |
| Web fetch tool | Reads a product's homepage and pricing page | Documented |
| Structured outputs | Forces each report into a fixed JSON schema we validate | Documented |

The AI never gets the last word on facts. See [02-architecture.md → Evidence rules](02-architecture.md#evidence-rules).

## What we deliberately don't use

- **Crunchbase / PitchBook:** good data, but paid (hundreds of EUR/month). Not worth it for a v1.
- **Scraping sites that forbid it** (LinkedIn, G2): legal risk, breaks often.
- **Lursoft (LV):** paid. The free register open data covers what we need first.
