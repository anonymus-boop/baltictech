# 04 · Costs and limitations

## Running costs (estimates, to be replaced with measured numbers)

| Item | Estimate | How it's calculated |
|---|---|---|
| **One AI research report** | ~$0.50 (range $0.30–1.50) | ~60k input tokens × $4/M = $0.24, ~8k output × $20/M = $0.16, ~10 web searches × $0.01 = $0.10. Depends mostly on how many pages it reads. |
| **Sales playbook, 3 languages** | ~$0.30 | Mostly output tokens. |
| **AI per month** at 2 opportunities/day | **~$50** | 2 × ~$0.80 × 30 days. A hard daily cap in code (`api_usage` table) makes this the ceiling, not a guess. |
| Data sources | €0 | GitHub, HN, YC mirror, Eurostat and registers are free. |
| Database (Neon free tier) | €0 at first | Free tier limits to check in M0. Our data is small. |
| Dashboard hosting (Vercel Hobby) | €0 | Hobby plan is for **non-commercial** use. Move to a paid plan if this becomes a business. |
| API + worker hosting | ~€5–10/month | Small VPS or container host. To price in M8. |
| **Total** | **~€5–60/month** | Mostly AI, and you control that with one setting. |

During development I'll run research at 0–1 reports/day and record the real cost of each one in `research_reports.cost_usd`, so these estimates get replaced with real numbers.

Optional cost lever (your call, not a default): using Claude Haiku 5.5 ($0.10 / $0.50 per M tokens) for cheap jobs like categorizing products would cost cents per month instead of dollars. Reports stay on Opus 5.5.

## Technical limitations

| Limitation | What we do about it |
|---|---|
| **GitHub stars aren't revenue.** A repo can trend because it's fun, not because anyone pays. | Stars only feed *momentum* (30% of the score). Commercial signals (pricing page, paid plans) are scored separately. |
| GitHub search returns at most 1,000 results per query. | Slice queries by creation date. |
| Anomaly detection needs history. | Scores show "warming up" for the first 14 days. Optional GH Archive backfill. |
| Pricing pages are often JavaScript-rendered or say "contact sales". | Missing prices are stored as *unknown*, never guessed. |
| AI can make things up. | Evidence rules enforced in code (see architecture doc). Numbers come from Python, not the model. |
| Web search in Latvian, Lithuanian and Estonian can miss small local players. | Show the exact search queries used, allow adding competitors by hand, check business registers. "No competitor found" stays a *Hypothesis* unless proven. |
| Product Hunt API forbids commercial use without permission. | Not used unless permission is granted. |
| YC data comes from an unofficial mirror. | Credited in the UI. Easy to swap if it disappears. |
| Register open data fields (e.g. NACE codes in Latvia's dataset) aren't confirmed yet. | Checked in M4 before building on them. Eurostat counts work either way. |

## Business and legal reality check

- **Ideas aren't protected, code and brands are.** Building a Latvian alternative to a US product is normal business. Copying their code depends on its licence (MIT is fine with credit, AGPL has strong conditions). Copying their name, logo or design is not okay.
- **Translation alone is rarely a moat.** The platform's job is to find cases where local needs actually differ: Latvian e-invoicing rules, local banks and payment methods, VID (tax authority) reporting, Latvian-speaking support. If a product works fine in English for Baltic customers, the score should say so.
- **Small markets.** Latvia has ~1.8M people. Many opportunities only make sense as LV + LT + EE together, which is why all three are in scope from day one.
- **No fake traction.** The platform never claims a product has customers without a source, and the sales playbooks are labeled untested until you log real field results.
