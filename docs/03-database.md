# 03 · Database

PostgreSQL 17. All tables have `id bigint generated always as identity` unless a natural key is shown, and `created_at timestamptz default now()`. Tables are added milestone by milestone through Alembic migrations, not all at once.

## Core relationships

```mermaid
erDiagram
  repositories ||--o{ repo_snapshots : "daily"
  repositories ||--o{ repo_metrics : "computed"
  products ||--o{ product_signals : "seen in"
  products }o--o{ repositories : "product_repos"
  products ||--o{ pricing_plans : has
  products ||--o{ opportunity_scores : scored
  products ||--o{ research_reports : researched
  research_reports ||--o{ claims : contains
  claims }o--o{ web_sources : "claim_sources"
  research_reports ||--o{ assumptions : uses
  research_reports ||--o{ sales_playbooks : produces
  products }o--o{ competitors : "product_competitors"
  users ||--o{ saved_opportunities : saves
  users ||--o{ notifications : receives
```

## Tables by area

### GitHub intelligence (M1)

| Table | Key columns | Notes |
|---|---|---|
| `repositories` | PK `github_id` (GitHub's own id, stable across renames), `node_id` (unique, for GraphQL), `full_name`, `description`, `homepage`, `language`, `topics text[]`, `license`, `created_on_github`, `archived`, `first_seen_at` | One row per repo we track. |
| `repo_snapshots` | PK (`repo_id`, `captured_on date`), `stars`, `forks`, `open_issues`, `latest_release`, `pushed_at` | One row per repo per day. The time series everything else is built on. Partition by month if it ever gets big. |
| `repo_metrics` | PK (`repo_id`, `computed_on`), `stars`, `stars_1d`, `stars_7d`, `stars_30d`, `stars_per_day`, `estimated`, `velocity_z`, `is_anomaly` | Recomputed daily from snapshots. `velocity_z` = today's gain vs the repo's own 14-day mean and spread. `estimated` is true while `stars_per_day` is total stars ÷ age (fewer than 7 days of snapshots). |

Topic and language trends are a query over `repo_metrics` (`GET /github/trends`), not a table: the data is small, and a table would only duplicate it.

### Products and signals (M3)

| Table | Key columns | Notes |
|---|---|---|
| `products` | `name`, `slug` (unique), `website_domain` (unique, nullable), `description`, `category`, `origin_country`, `status` (`new` → `shortlisted` → `researching` → `researched` / `rejected`) | The thing we evaluate. A repo, an HN post and a YC company can all point to the same product. |
| `product_signals` | `product_id`, `source` (`github`, `hackernews`, `yc`, `producthunt`), `external_id`, `url`, `title`, `metric` (stars / points), `payload jsonb`, `observed_at` | Unique on (`source`, `external_id`) so re-running a collector never duplicates data. |
| `product_repos` | PK (`product_id`, `repo_id`) | Link table. |
| `pricing_plans` | `product_id`, `plan_name`, `amount numeric(10,2)`, `currency`, `period` (`month`/`year`/`once`), `unit` (`per_user`, `flat`, `usage`), `source_url`, `captured_at` | Prices are always stored with the URL they came from. |
| `opportunity_scores` | `product_id`, `scored_at`, `momentum`, `commercial`, `localization_need`, `baltic_gap`, `total`, `scoring_version` | History kept, so you can see a product climbing the ranking. |

### Baltic market (M4)

| Table | Key columns | Notes |
|---|---|---|
| `market_stats` | PK (`country`, `indicator`, `code`, `year`), `value`, `label`, `level`, `dataset` | Eurostat figures (built in M4): enterprises per NACE activity (`level` 0 = sector … 4 = specific activity, e.g. Q8623 dental practices) and GDP per capita in PPS (`code` = TOTAL). ~8,000 rows. |
| `competitors` | `name`, `country` (`LV`/`LT`/`EE`/`EU`/`US`), `website`, `registry_code`, `description`, `languages text[]` | Local and regional players. |
| `product_competitors` | PK (`product_id`, `competitor_id`), `relation` (`direct`, `partial`, `adjacent`), `found_via` (search query or register) | Stores *how* we found it, so "no competitor found" is auditable. |

### AI research (M5)

| Table | Key columns | Notes |
|---|---|---|
| `research_reports` | `product_id`, `version`, `status` (`queued`/`running`/`done`/`failed`), `model`, `input_tokens`, `output_tokens`, `searches`, `cost_usd`, `error`, `completed_at` | Every report records exactly what it cost. |
| `report_sections` | PK (`report_id`, `kind`), `content jsonb` | `kind`: `product`, `business`, `baltic_market`, `swot`, `costs`, `pricing`, `acquisition`, `risks`. Validated against Pydantic schemas before saving. |
| `claims` | `report_id`, `section`, `text`, `status` (`verified`/`estimate`/`hypothesis`), `confidence` | The evidence rules from [02-architecture.md](02-architecture.md#evidence-rules) are enforced on insert. |
| `web_sources` | `url` (unique), `title`, `fetched_at`, `content_hash` | Every page the AI read. |
| `claim_sources` | PK (`claim_id`, `source_id`) | A *verified* claim must have at least one row here. |
| `assumptions` | `report_id`, `key`, `value numeric`, `unit`, `status`, `note`, `edited_by` | Editable in the UI. Break-even is recomputed from these, never stored as AI text. |

### Sales (M6)

| Table | Key columns | Notes |
|---|---|---|
| `sales_playbooks` | `report_id`, `language` (`lv`/`lt`/`et`/`en`), `kind` (`icp`, `email`, `phone`, `in_person`, `objections`, `demo`, `onboarding`), `content jsonb` | Latvian generated first. |
| `field_notes` | `product_id`, `user_id`, `business_type`, `outcome` (`no_interest`, `follow_up`, `demo_booked`, `paid`), `objection`, `note`, `visited_on` | Your real door-to-door results. This is how the platform learns what actually works. |

### Users, alerts, operations (M2, M7)

| Table | Key columns | Notes |
|---|---|---|
| `users`, `sessions`, `accounts` | Managed by Better Auth | Plus a `role` column. |
| `saved_opportunities` | PK (`user_id`, `product_id`), `note` | |
| `alert_rules` | `user_id`, `kind` (`repo_anomaly`, `new_high_score`, `competitor_found`), `threshold jsonb` | |
| `notifications` | `user_id`, `kind`, `title`, `body`, `entity_type`, `entity_id`, `read_at` | |
| `job_runs` | `job`, `started_at`, `finished_at`, `status`, `items`, `error`, `meta jsonb` | Shown on an admin "system health" page. |
| `api_usage` | PK (`provider`, `day`), `requests`, `cost_usd` | Used for the daily AI budget cap. |

## Indexes worth calling out

- `repo_snapshots (captured_on)` for "everything from yesterday" queries.
- `repo_metrics (computed_on, velocity_z desc)` for the anomaly list.
- `products` GIN trigram index on `name` for dedupe.
- `opportunity_scores (scored_at desc, total desc)` for the ranking page.
