# 02 · Architecture

## The idea in one diagram

```mermaid
flowchart LR
  subgraph Sources
    GH[GitHub REST + GraphQL]
    HN[Hacker News]
    YC[YC directory]
    EU[Eurostat]
    REG[LV / LT / EE registers]
  end

  subgraph Worker["Worker (Python, scheduled jobs)"]
    C[Collectors] --> N[Normalize + dedupe]
    N --> S[Scoring engine]
    S -->|top N per day| R[AI research pipeline]
    R --> E[Evidence checker]
    E --> B[Business calculator]
  end

  subgraph Data
    DB[(PostgreSQL)]
  end

  subgraph API["API (FastAPI)"]
    A[REST + OpenAPI]
  end

  subgraph Web["Dashboard (Next.js)"]
    UI[Market overview · Rankings · Reports · Sales playbooks]
  end

  Sources --> C
  Worker <--> DB
  A <--> DB
  UI -->|typed client generated from OpenAPI| A
  R <-->|web search + fetch| CL[Claude API]
```

Three processes, one database:

1. **Worker** collects data on a schedule, scores it, and runs AI research on the best candidates.
2. **API** serves everything to the dashboard. It never calls external sources itself, so the dashboard stays fast and doesn't break when GitHub is slow.
3. **Dashboard** is what you demo.

## Tech stack and why

| Layer | Choice | Why this and not something else |
|---|---|---|
| Backend language | **Python 3.13** | Best ecosystem for data work and AI SDKs. Pinned to 3.13 (not your installed 3.15) because some libraries lag new Python releases. |
| Package manager | **uv** | Fast, one lockfile, manages the Python version too. |
| API | **FastAPI + Pydantic v2** | Generates an OpenAPI spec automatically, so the frontend gets typed API calls for free. Validation at the boundary is built in. |
| Database | **PostgreSQL 17** (hosted on **Neon**, free tier) | Relational data with real relationships (products → reports → claims → sources). JSONB for flexible report content. Neon gives a free hosted DB plus database branches for tests. No Docker needed (you don't have it installed). |
| ORM + migrations | **SQLAlchemy 2 + Alembic** | Industry standard. Every schema change is a reviewed migration file. |
| Background jobs | **GitHub Actions scheduled workflows** for now; a Postgres-based queue (Procrastinate) once there's a deployed worker | There's no server until M8, and a daily job doesn't need one: Actions runs it for free on GitHub's machines. Retries happen inside the collector, and every run is recorded in `job_runs`. The AI research jobs (M5) will likely need a real queue. |
| AI | **Anthropic Python SDK**, Claude Opus 5.5, with web search, web fetch and structured outputs | Web search lets the model find Baltic competitors in Latvian, Lithuanian and Estonian. Structured outputs force a fixed report schema we can validate. |
| Frontend | **Next.js (App Router) + TypeScript** | Most in-demand frontend stack in job ads. Server components keep the dashboard fast. |
| Styling | **Tailwind CSS** + our own design tokens | Fast to build. Custom tokens so it doesn't look like a template (see roadmap M2). |
| Charts | **Plain HTML/CSS bars** for now; a chart library (e.g. Recharts) once there are time series to plot | Ranked bars are a few lines of CSS, accessible (values are real text) and need no dependency. Line charts only make sense after weeks of snapshots. |
| API types | **openapi-typescript** | Generates TS types from FastAPI's spec. If the backend changes a field, the frontend build fails instead of the UI silently breaking. |
| Auth | **Better Auth** in Next.js, JWT plugin; FastAPI verifies tokens via JWKS | Open source, stores users in our own Postgres, supports roles. For each API call the dashboard signs a 15-minute EdDSA token; FastAPI checks it against the dashboard's public keys, so no secret is shared. Built in M2. |
| Logging | **structlog** (JSON logs) + a `job_runs` table | Every job run is visible in the dashboard: what ran, how long, how many items, what failed. |
| Quality | **ruff, mypy, pytest** (backend) · **ESLint, Vitest, Playwright** (frontend) · **GitHub Actions CI** | Every PR is linted, type-checked and tested. Green CI badge on the README matters to reviewers. |

**Tradeoff I'm accepting:** two languages (Python + TypeScript) mean more tooling than an all-TypeScript stack. In exchange, the data and AI code is in the language most data teams actually use, and the project shows range.

## Repository layout

```
baltictech/
├─ backend/
│  ├─ src/baltictech/
│  │  ├─ core/          config, logging, errors
│  │  ├─ db/            SQLAlchemy models, session, Alembic migrations
│  │  ├─ collectors/    github.py, hackernews.py, yc.py, eurostat.py, registers.py
│  │  ├─ scoring/       momentum, commercial signal, localization need, baltic gap
│  │  ├─ research/      Claude client, prompts, report schemas, evidence checker
│  │  ├─ business/      pricing, costs, break-even (pure functions, no AI)
│  │  ├─ api/           FastAPI routers
│  │  └─ jobs/          scheduled tasks
│  └─ tests/            unit tests + recorded API fixtures
├─ web/                 Next.js dashboard
├─ docs/                these design docs
└─ .github/workflows/   CI
```

One Python package with two entrypoints (`api` and `worker`) so they share models and config.

## The pipeline, step by step

### 1. Collect (deterministic, scheduled)
Each collector implements the same small interface: `fetch() → list[RawSignal]`. Collectors only fetch and store raw data. They don't score or interpret. That keeps each one small and easy to test with recorded responses.

### 2. Normalize and dedupe
A GitHub repo, a Show HN post and a YC company can be the same product. We match on website domain first, then fuzzy name match (Postgres `pg_trgm`). Each product keeps links to every signal that mentioned it.

### 3. Score (deterministic, explainable)
Every product gets a 0–100 score from four parts. Each part is a pure function with unit tests, and the dashboard shows the breakdown, not just the total.

| Part | Weight | Based on |
|---|---|---|
| Momentum | 30 | Star velocity vs the repo's own baseline, HN points, YC recency |
| Commercial signal | 25 | Has a pricing page? Paid plans found? Subscription model? |
| Localization need | 25 | Does the product talk to end customers or non-technical staff in their language? (invoicing, booking, support, HR: high · developer tools: low, devs work in English) |
| Baltic gap | 20 | Filled after research: how many LV/LT/EE competitors exist and how good they are |

Weights live in config and every score row stores the scoring version, so rankings stay reproducible when we tune them.

### 4. AI research (only the shortlist)
Only the top N products per day (default 2, configurable) get a full report. That's what keeps costs predictable.

The research job gives Claude the product's signals and asks it to fill a strict JSON schema. It can use web search and web fetch to read the product's site and pricing page, and to search for competitors **in local languages** (for example "rēķinu programma", "sąskaitų išrašymo programa", "arvete programm" for invoicing).

### 5. Evidence check (code, not the model) <a id="evidence-rules"></a>
Every statement in a report is a **claim** with one of three labels:

| Label | Meaning | Rule enforced in code |
|---|---|---|
| **Verified** | Backed by a source we fetched | Must link at least one fetched URL. If not, it's downgraded to *Hypothesis*. |
| **Estimate** | A number from a stated formula or assumption | Must reference the assumption it comes from. |
| **Hypothesis** | AI judgment, untested | Shown with a different style in the UI. |

Hard rules:
- The model may never state that a product has customers or revenue without a source.
- "There is no Latvian competitor" can only be *Verified* if the search queries used are stored and shown. Otherwise it's a *Hypothesis*: absence of search results isn't proof of absence.

### 6. Business numbers (code, not the model)
The model *proposes* assumptions (price, churn, development hours, conversion rate), each labeled *Estimate*. Python does the maths: TAM from Eurostat enterprise counts, EUR pricing from the purchasing-power index, monthly costs, break-even month. You can edit any assumption in the dashboard and the numbers recompute instantly. This avoids the classic AI failure of confident but wrong arithmetic.

### 7. Sales playbook
Generated per opportunity in Latvian first, then Lithuanian and Estonian: ideal customer profile, which businesses to visit (with real counts from Eurostat), the door-to-door pitch, phone script, cold email, objections and answers, demo plan, onboarding steps. Always labeled *AI-generated, untested in the field*. When you actually test a pitch, you log the result and the playbook shows real outcomes next to the AI's guess.

## Security

- Secrets only in environment variables, never in the repo. `.env.example` documents them.
- All external text (READMEs, web pages) is untrusted. It's escaped in the UI, and the research prompt treats fetched pages as data, not instructions (prompt injection defence).
- Outbound fetches: http/https only, timeouts, size caps, no internal IP ranges (SSRF protection).
- Auth on every API route except `/health`. Roles: `admin`, `analyst`, `viewer`.
- Spending caps: the worker stops AI research when the daily budget (stored in `api_usage`) is used up.

## Scalability, honestly

This will run fine for years on one small server. The data is small (thousands of repos, hundreds of products). The design choices that would matter at bigger scale are already there: stateless API, jobs in a queue, snapshots table that can be partitioned by month. I'm not adding Kafka, Kubernetes or microservices. They'd make the project look bigger and work worse.
