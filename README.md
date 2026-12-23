# BalticTech

**Market intelligence for building Baltic alternatives to proven US software.**

BalticTech watches what's growing in the US tech market (GitHub momentum, Hacker News launches, new YC startups), researches the products behind it, and checks whether a localized version could work in **Latvia** (primary), **Lithuania** and **Estonia**: real competition, real business counts, EUR pricing, and a practical sales plan in the local language.

> Status: **M0 foundations**. Backend + frontend skeletons, CI, database and health check. See the [roadmap](docs/05-roadmap.md).

## Why it's different from "ask an AI for startup ideas"

- **Real data first.** Business counts and purchasing power come from Eurostat, momentum from our own daily GitHub snapshots, prices from the products' own pricing pages, each stored with its source.
- **Every claim is labeled.** *Verified* (has a source), *Estimate* (from a stated assumption) or *Hypothesis* (AI judgment). Enforced in code, not just asked of the model.
- **Maths is done by code.** The AI proposes assumptions. Python calculates pricing, costs and break-even, and you can edit every assumption.
- **Sales is part of the product.** Door-to-door pitches, phone scripts and objection handling in Latvian, plus a log of real field results.

## Design docs

1. [Data sources](docs/01-data-sources.md): what was tested live, limits, terms
2. [Architecture](docs/02-architecture.md): system design, tech choices and why, evidence rules
3. [Database](docs/03-database.md): schema and relationships
4. [Costs and limitations](docs/04-costs-and-limits.md): running costs, technical and business limits
5. [Roadmap](docs/05-roadmap.md): milestones with "done when" criteria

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

**Frontend** (`web/`):

```bash
npm install
npm run dev                   # http://localhost:3000
```

Checks: `npm run lint` · `npm run typecheck` · `npm test`

## Stack

Python 3.13 · FastAPI · PostgreSQL (Neon) · SQLAlchemy + Alembic · Procrastinate · Anthropic Claude API · Next.js + TypeScript · Tailwind · Better Auth · GitHub Actions
