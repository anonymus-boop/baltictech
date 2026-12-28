# BalticTech

**Market intelligence for building Baltic alternatives to proven US software.**

**[Live demo → baltictech.vercel.app](https://baltictech.vercel.app)**: press "Try the demo", no sign-up needed.

BalticTech watches what's growing in the US tech market (GitHub momentum, Hacker News launches, new YC startups), researches the products behind it, and checks whether a localized version could work in **Latvia** (primary), **Lithuania** and **Estonia**: real competition, real business counts, EUR pricing, and a practical sales plan in the local language.

> Status: **M3 + M4 done**. Daily collection of US GitHub momentum, Show HN launches and new YC B2B companies with pricing checks and explainable opportunity scores, plus official Eurostat business counts for Latvia, Lithuania and Estonia. See the [roadmap](docs/05-roadmap.md).

![Market overview: headline numbers, fastest-growing topics and languages among new US GitHub repos](docs/images/overview.jpg)

<p>
  <img src="docs/images/trends.jpg" alt="GitHub trends page: new US repos ranked by stars per day, with estimates marked est." width="72%">
  <img src="docs/images/mobile.jpg" alt="The market overview on a phone" width="24%">
</p>

*Real data from the daily collection on 2026-12-23. Values marked "est." are estimates until a week of daily snapshots exists.*

## Why it's different from "ask an AI for startup ideas"

- **Real data first.** Business counts and purchasing power come from Eurostat, momentum from our own daily GitHub snapshots, prices from the products' own pricing pages, each stored with its source.
- **Every score is explained.** Each opportunity shows the reasons behind its points, and every estimate in the UI is tagged "est.". Unknown prices stay unknown instead of being guessed.
- **Planned (M5):** AI research reports where every claim is labeled *Verified*, *Estimate* or *Hypothesis*, and code (not the AI) calculates pricing, costs and break-even from editable assumptions.
- **Planned (M6):** sales playbooks in Latvian: door-to-door pitches, phone scripts and objection handling.

## Case study

**The problem.** Software that works in the US often has no good Latvian, Lithuanian or Estonian version. Finding which products are worth localizing takes days of manual research: what is growing, what it costs, how many local businesses could buy it.

**How it works.** A GitHub Actions job runs every morning. It collects fast-growing US GitHub repos, Show HN launches and new US B2B YC companies, checks product pricing pages, and loads official Eurostat business counts for the Baltics. Everything goes into PostgreSQL (Neon). A FastAPI backend serves it to a Next.js dashboard, and the two halves trust each other through short-lived signed tokens.

**Three problems found and fixed:**
1. **Sign-in broke on the live site.** Local development and production shared one database, so the login key had been encrypted with the local secret, and production couldn't read it. Fix: a separate database branch for development, and a rule that environments never share a database.
2. **Searching "dental" returned "incidental".** The search matched text inside words. It now matches only at the start of words, with a test that would catch the old behavior.
3. **The pricing checker was fooled.** A redirect to a login page and single-page apps that answer every URL counted as "pricing pages". It now ignores redirects to other sites and pages that never mention pricing.

**What's next.** AI research reports that check for existing Baltic competitors (M5), then sales playbooks in Latvian (M6).

## Design docs

1. [Data sources](docs/01-data-sources.md): what was tested live, limits, terms
2. [Architecture](docs/02-architecture.md): system design, tech choices and why, evidence rules
3. [Database](docs/03-database.md): schema and relationships
4. [Costs and limitations](docs/04-costs-and-limits.md): running costs, technical and business limits
5. [Roadmap](docs/05-roadmap.md): milestones with "done when" criteria
6. [Design direction](docs/06-design.md): references, tokens, contrast, UI states

## Run it locally

Needs [uv](https://docs.astral.sh/uv/) and Node.js 24.15+.

**Backend** (`backend/`):

```bash
cp .env.example .env          # then put your Postgres/Neon URL in DATABASE_URL
uv sync
uv run alembic upgrade head
uv run uvicorn baltictech.api.main:app --reload
# http://127.0.0.1:8000/health  ·  API docs: http://127.0.0.1:8000/docs
```

Checks: `uv run ruff check .` · `uv run mypy` · `uv run pytest`

Collect GitHub data once (the same command the daily workflow runs):

```bash
GITHUB_TOKEN=$(gh auth token) uv run python -m baltictech.jobs.github_daily
```

The `/github/*` endpoints need a signed-in user, so look at the data through the dashboard.

**Frontend** (`web/`):

```bash
cp .env.example .env.local    # same DATABASE_URL, plus a random BETTER_AUTH_SECRET
npm install
npx auth@1.7.31 migrate --config src/lib/auth.ts --yes   # creates the login tables (once)
npm run dev                   # http://localhost:3000, then "Create one" to sign up
```

New accounts get the `viewer` role. Checks: `npm run lint` · `npm run typecheck` · `npm test`

After changing the API, regenerate the dashboard's types (CI fails if you forget):

```bash
cd backend && uv run python -m baltictech.api.export_openapi ../web/src/lib/api/openapi.json
cd ../web && npm run gen:api
```

## Deployment

All on free plans, €0/month:

| Part | Where | How it updates |
|---|---|---|
| Dashboard (`web/`) | Vercel Hobby, Frankfurt | Every merge to `main`; each PR gets a preview build |
| API (`backend/`) | Vercel Hobby, Frankfurt (`backend/main.py` entrypoint) | Same |
| Database | Neon Postgres: branch `main` = production, branch `dev` = local development | — |
| Daily GitHub collection | GitHub Actions, 04:17 UTC | Scheduled |

Local development must never use the production database branch: the login system's signing keys are encrypted with each environment's own secret, so sharing a database between environments breaks sign-in.

## Stack

Python 3.13 · FastAPI · PostgreSQL (Neon) · SQLAlchemy + Alembic · httpx2 · Anthropic Claude API · Next.js + TypeScript · Tailwind · Better Auth · GitHub Actions
