# 05 · Roadmap

Each milestone ends with something that **runs, is tested, and is merged through a pull request with green CI**. No milestone starts until the previous one works. Rough time estimates assume part-time work alongside school.

## M0 · Foundations (~1 week)
- Repo structure, `uv` backend, Next.js frontend, `.env.example`
- ruff, mypy, pytest, ESLint, Vitest
- GitHub Actions CI on every PR
- Neon database + first Alembic migration
- `GET /health` that checks the DB connection

**Done when:** CI is green and `/health` returns OK against the real database.

## M1 · GitHub intelligence (~2 weeks)
- GitHub collector: REST search for new fast-growing repos, GraphQL daily snapshots
- Tables: `repositories`, `repo_snapshots`, `repo_metrics`, `job_runs` (topic trends are a query)
- Star velocity + anomaly detection (z-score vs the repo's own baseline)
- Scheduled daily job with retries
- API endpoints: trending repos, anomalies, tech trends
- Tests with recorded GitHub responses (no live calls in CI)

**Done when:** the job has run on its own for 3 days and the API returns real velocity data.

## M2 · Dashboard shell + auth (~2 weeks)
- **Design first:** study 3–5 real references (market intelligence and dev-tool dashboards), write a short design direction, build tokens (color, type, spacing, motion) before any screen
- Login, roles, protected routes
- Market overview page + trending repos page with charts
- Typed API client generated from OpenAPI
- Empty, loading and error states on every view. Keyboard and contrast checks

**Done when:** you can log in and see real GitHub data, checked at mobile and desktop widths.

## M3 · US startup signals (~2 weeks)
- Hacker News (Show HN) and YC collectors
- `products`, `product_signals`, dedupe by domain + fuzzy name
- Pricing page detection and plan extraction (`pricing_plans`, with source URLs)
- Scoring engine v1 (momentum, commercial, localization need) with unit tests
- Opportunity rankings page with score breakdown

**Done when:** the ranking shows real US products with explainable scores.

## M4 · Baltic market data (~1–2 weeks)
- Eurostat collector: enterprise counts per sector, GDP per capita PPS for LV/LT/EE
- Check and import LV / EE / LT register open data
- ~~`competitors` + manual "add competitor" in the UI~~ moved to M5, where research reports use them (the Latvian register has no activity codes, so competitor checks are by name)

**Done when:** for a given sector, the app shows how many target businesses exist in each Baltic country, from real data.

## M5 · AI research reports (~3 weeks)
- Claude research pipeline with web search + fetch + structured outputs
- Evidence checker (verified / estimate / hypothesis) enforced in code
- Product, business, Baltic market, SWOT, risks sections
- Business calculator: EUR pricing, costs, break-even from editable assumptions
- Cost tracking per report + daily budget cap
- Report page with sources and labels visible

**Done when:** 5 real reports exist, every *verified* claim links a source, and each report's cost is recorded.

## M6 · Sales playbooks (~2 weeks)
- Latvian first, then Lithuanian and Estonian
- Ideal customer profile, door-to-door pitch, phone script, cold email, objections, demo plan, onboarding
- `field_notes`: log real visits and outcomes, shown next to the AI's suggestions

**Done when:** one opportunity has a full Latvian playbook and you've logged at least one real conversation with a business.

## M7 · Alerts, saved items, polish (~1–2 weeks)
- Saved opportunities, alert rules, in-app notifications (email later)
- System health page from `job_runs`
- Pricing comparison view (US price vs suggested Baltic EUR price)

## M8 · Deploy + case study (~1 week)
- Production deploy of web, API and worker
- Seeded demo account for interviewers
- README case study: problem, architecture, one real opportunity it found, what you learned
- Short demo video

## What to show in an interview
1. The live dashboard with real data.
2. One report, pointing out which claims are verified and which are hypotheses. This shows judgment, not just code.
3. The architecture doc and one tricky problem you solved (the evidence checker or anomaly detection are good ones).
4. Your field notes from a real business visit.
