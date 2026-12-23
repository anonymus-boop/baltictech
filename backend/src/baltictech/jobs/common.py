"""Shared job plumbing: bulk upserts and the job_runs audit trail."""

from collections.abc import Callable
from typing import Any

import structlog
from sqlalchemy import Engine, func, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from baltictech.core.config import get_settings
from baltictech.core.logging import configure_logging
from baltictech.db.models import Base, JobRun
from baltictech.db.session import get_engine

CHUNK = 1000  # rows per INSERT, far below Postgres' 65,535 parameter limit

log = structlog.get_logger()


def upsert(
    session: Session, model: type[Base], rows: list[dict[str, Any]], keys: list[str]
) -> None:
    """Insert rows, or update them when their key already exists. Makes jobs safe to re-run."""
    for start in range(0, len(rows), CHUNK):
        stmt = insert(model).values(rows[start : start + CHUNK])
        changes = {col: stmt.excluded[col] for col in rows[0] if col not in keys}
        session.execute(stmt.on_conflict_do_update(index_elements=keys, set_=changes))


def run_job(name: str, work: Callable[[Session], dict[str, int]], items_key: str) -> int:
    """Run `work` in one transaction, record the run in job_runs, return a process exit code."""
    settings = get_settings()
    configure_logging(settings.log_level, json=settings.app_env == "prod")
    engine = get_engine()

    with Session(engine) as session:
        job = JobRun(job=name, status="running")
        session.add(job)
        session.commit()
        job_id = job.id

    try:
        with Session(engine) as session:
            counts = work(session)
            session.commit()
    except Exception as exc:
        log.exception("job_failed", job=name)
        _finish(engine, job_id, "failed", error=f"{type(exc).__name__}: {exc}"[:2000])
        return 1

    _finish(engine, job_id, "success", items=counts[items_key], meta=counts)
    log.info("job_succeeded", job=name, **counts)
    return 0


def _finish(engine: Engine, job_id: int, status: str, **values: Any) -> None:
    with Session(engine) as session:
        session.execute(
            update(JobRun)
            .where(JobRun.id == job_id)
            .values(status=status, finished_at=func.now(), **values)
        )
        session.commit()
