"""Read-only GitHub intelligence endpoints. All answers use the latest day of metrics."""

from datetime import date, datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from baltictech.core.auth import current_user
from baltictech.db.models import JobRun, RepoMetric, Repository
from baltictech.db.session import get_session
from baltictech.jobs.github_daily import JOB_NAME

router = APIRouter(prefix="/github", tags=["github"], dependencies=[Depends(current_user)])

SessionDep = Annotated[Session, Depends(get_session)]
Limit = Annotated[int, Query(ge=1, le=100)]


class RepoTrend(BaseModel):
    full_name: str
    url: str
    description: str | None
    language: str | None
    topics: list[str]
    stars: int
    stars_1d: int | None
    stars_7d: int | None
    stars_per_day: float
    estimated: bool  # stars_per_day = total stars / age until 7 days of snapshots exist
    velocity_z: float | None
    is_anomaly: bool
    computed_on: date


class TrendGroup(BaseModel):
    name: str
    repos: int
    stars_per_day: float


class LastRun(BaseModel):
    status: str
    started_at: datetime
    finished_at: datetime | None


class Overview(BaseModel):
    tracked_repos: int
    latest_day: date | None
    scored_repos: int
    estimated_repos: int  # scored from total stars / age, not yet from 7 days of snapshots
    anomalies: int
    last_run: LastRun | None


def _latest_day(session: Session) -> date | None:
    return session.scalar(select(func.max(RepoMetric.computed_on)))


@router.get("/overview")
def overview(session: SessionDep) -> Overview:
    """Headline numbers for the dashboard."""
    day = _latest_day(session)
    scored = estimated = anomalies = 0
    if day is not None:
        scored, estimated, anomalies = session.execute(
            select(
                func.count(),
                func.count().filter(RepoMetric.estimated),
                func.count().filter(RepoMetric.is_anomaly),
            ).where(RepoMetric.computed_on == day)
        ).one()
    run = session.scalars(
        select(JobRun).where(JobRun.job == JOB_NAME).order_by(JobRun.id.desc()).limit(1)
    ).first()
    return Overview(
        tracked_repos=session.scalar(select(func.count()).select_from(Repository)) or 0,
        latest_day=day,
        scored_repos=scored,
        estimated_repos=estimated,
        anomalies=anomalies,
        last_run=LastRun(status=run.status, started_at=run.started_at, finished_at=run.finished_at)
        if run
        else None,
    )


def _repo_trends(session: Session, *conditions: Any, order_by: Any, limit: int) -> list[RepoTrend]:
    day = _latest_day(session)
    if day is None:
        return []
    rows = session.execute(
        select(Repository, RepoMetric)
        .join(RepoMetric, RepoMetric.repo_id == Repository.github_id)
        .where(RepoMetric.computed_on == day, *conditions)
        .order_by(order_by)
        .limit(limit)
    )
    return [
        RepoTrend(
            full_name=repo.full_name,
            url=f"https://github.com/{repo.full_name}",
            description=repo.description,
            language=repo.language,
            topics=repo.topics,
            stars=metric.stars,
            stars_1d=metric.stars_1d,
            stars_7d=metric.stars_7d,
            stars_per_day=metric.stars_per_day,
            estimated=metric.estimated,
            velocity_z=metric.velocity_z,
            is_anomaly=metric.is_anomaly,
            computed_on=metric.computed_on,
        )
        for repo, metric in rows
    ]


@router.get("/trending")
def trending(
    session: SessionDep, limit: Limit = 25, language: str | None = None
) -> list[RepoTrend]:
    """Fastest-growing tracked repos by stars per day."""
    conditions = [Repository.language == language] if language else []
    return _repo_trends(session, *conditions, order_by=RepoMetric.stars_per_day.desc(), limit=limit)


@router.get("/anomalies")
def anomalies(session: SessionDep, limit: Limit = 25) -> list[RepoTrend]:
    """Repos growing far faster than their own recent baseline. Empty until 7+ days of history."""
    return _repo_trends(
        session, RepoMetric.is_anomaly, order_by=RepoMetric.velocity_z.desc(), limit=limit
    )


@router.get("/trends")
def trends(
    session: SessionDep, by: Literal["topic", "language"] = "topic", limit: Limit = 20
) -> list[TrendGroup]:
    """Which topics or languages are gaining the most stars per day across tracked repos."""
    day = _latest_day(session)
    if day is None:
        return []
    name = func.unnest(Repository.topics) if by == "topic" else Repository.language
    per_repo = (
        select(name.label("name"), RepoMetric.stars_per_day)
        .join(RepoMetric, RepoMetric.repo_id == Repository.github_id)
        .where(RepoMetric.computed_on == day)
        .subquery()
    )
    total = func.sum(per_repo.c.stars_per_day)
    rows = session.execute(
        select(per_repo.c.name, func.count(), total)
        .where(per_repo.c.name.is_not(None))
        .group_by(per_repo.c.name)
        .order_by(total.desc())
        .limit(limit)
    )
    return [
        TrendGroup(name=group, repos=repos, stars_per_day=round(spd, 2))
        for group, repos, spd in rows
    ]
