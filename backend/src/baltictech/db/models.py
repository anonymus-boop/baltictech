from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Repository(Base):
    """A GitHub repository we track."""

    __tablename__ = "repositories"

    # GitHub's own numeric id: stable across renames, so it's the natural primary key.
    github_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    node_id: Mapped[str] = mapped_column(String(64), unique=True)  # needed for GraphQL lookups
    full_name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    homepage: Mapped[str | None] = mapped_column(Text)
    language: Mapped[str | None] = mapped_column(String(100))
    topics: Mapped[list[str]] = mapped_column(ARRAY(String(100)), server_default="{}")
    license: Mapped[str | None] = mapped_column(String(100))
    created_on_github: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    archived: Mapped[bool] = mapped_column(server_default="false")
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class RepoSnapshot(Base):
    """One row per repo per day: the time series everything else is computed from."""

    __tablename__ = "repo_snapshots"

    repo_id: Mapped[int] = mapped_column(
        ForeignKey("repositories.github_id", ondelete="CASCADE"), primary_key=True
    )
    captured_on: Mapped[date] = mapped_column(Date, primary_key=True, index=True)
    stars: Mapped[int]
    forks: Mapped[int]
    open_issues: Mapped[int]
    latest_release: Mapped[str | None] = mapped_column(String(200))
    pushed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RepoMetric(Base):
    """Star velocity for one repo on one day, recomputed from snapshots."""

    __tablename__ = "repo_metrics"
    __table_args__ = (Index("ix_repo_metrics_day_velocity", "computed_on", "stars_per_day"),)

    repo_id: Mapped[int] = mapped_column(
        ForeignKey("repositories.github_id", ondelete="CASCADE"), primary_key=True
    )
    computed_on: Mapped[date] = mapped_column(Date, primary_key=True)
    stars: Mapped[int]
    stars_1d: Mapped[int | None]
    stars_7d: Mapped[int | None]
    stars_30d: Mapped[int | None]
    stars_per_day: Mapped[float]
    # True while stars_per_day is total stars / age, because there's < 7 days of snapshots.
    estimated: Mapped[bool]
    velocity_z: Mapped[float | None]
    is_anomaly: Mapped[bool]


class JobRun(Base):
    """Audit trail for scheduled jobs: what ran, how long, how much, what failed."""

    __tablename__ = "job_runs"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    job: Mapped[str] = mapped_column(String(100), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20))  # running | success | failed
    items: Mapped[int] = mapped_column(server_default="0")
    error: Mapped[str | None] = mapped_column(Text)
    meta: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default="{}")


class MarketStat(Base):
    """Official statistics for one Baltic country (Eurostat), e.g. enterprises per activity."""

    __tablename__ = "market_stats"

    country: Mapped[str] = mapped_column(String(2), primary_key=True)  # LV, LT, EE
    indicator: Mapped[str] = mapped_column(String(40), primary_key=True)
    code: Mapped[str] = mapped_column(String(20), primary_key=True)  # NACE code, or TOTAL
    year: Mapped[int] = mapped_column(primary_key=True)
    value: Mapped[float]
    label: Mapped[str] = mapped_column(Text)
    # NACE depth: 0 sector (M), 2 division (M69), 3 group, 4 class (M6910); -1 whole country
    level: Mapped[int]
    dataset: Mapped[str] = mapped_column(String(40))


class Product(Base):
    """A US product seen on Hacker News or YC. One row per website (see collectors.products)."""

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    key: Mapped[str] = mapped_column(String(300), unique=True)  # e.g. "stormy.ai"
    name: Mapped[str] = mapped_column(String(200))
    website: Mapped[str | None] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # Pricing, from the product's own pricing page. Never guessed: unknown stays NULL.
    pricing_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    has_pricing_page: Mapped[bool | None]
    price_monthly_usd: Mapped[float | None]  # cheapest paid monthly price found
    pricing_url: Mapped[str | None] = mapped_column(Text)


class ProductSignal(Base):
    """Where a product was seen: a Show HN post (metric = points) or a YC listing (team size)."""

    __tablename__ = "product_signals"

    source: Mapped[str] = mapped_column(String(20), primary_key=True)  # hackernews | yc
    external_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    url: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text)
    metric: Mapped[int]
    detail: Mapped[str | None] = mapped_column(String(50))  # YC batch, e.g. "Winter 2026"
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class OpportunityScore(Base):
    """Daily, explainable score per product. Baltic gap (20 points) is added in M5."""

    __tablename__ = "opportunity_scores"

    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), primary_key=True
    )
    scored_on: Mapped[date] = mapped_column(Date, primary_key=True, index=True)
    momentum: Mapped[int]
    commercial: Mapped[int]
    localization_need: Mapped[int]
    total: Mapped[int]
    reasons: Mapped[list[str]] = mapped_column(JSONB)
    scoring_version: Mapped[int]
