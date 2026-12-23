"""Daily GitHub job: discover new repos, snapshot every tracked repo, recompute star metrics.

Run with:  python -m baltictech.jobs.github_daily
Safe to re-run on the same day: every write is an upsert keyed by (repo, day).
"""

import sys
from collections import defaultdict
from dataclasses import asdict
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from baltictech.collectors.github import GitHubClient, RepoInfo
from baltictech.core.config import Settings, get_settings
from baltictech.db.models import RepoMetric, Repository, RepoSnapshot
from baltictech.jobs.common import run_job, upsert
from baltictech.scoring.momentum import compute_star_metrics

JOB_NAME = "github_daily"
HISTORY_DAYS = 31  # enough for the 30-day gain


def run(session: Session, client: GitHubClient, settings: Settings, today: date) -> dict[str, int]:
    """Does the work inside the caller's transaction. The caller commits."""
    discovered = client.search_new_repos(
        created_since=today - timedelta(days=settings.github_discovery_days),
        min_stars=settings.github_min_stars,
        max_pages=settings.github_max_pages,
    )
    upsert(session, Repository, [_repo_row(repo) for repo in discovered], ["github_id"])

    node_ids = list(session.scalars(select(Repository.node_id).where(~Repository.archived)))
    stats = client.fetch_stats(node_ids)
    snapshot_rows = [
        {
            "repo_id": s.github_id,
            "captured_on": today,
            "stars": s.stars,
            "forks": s.forks,
            "open_issues": s.open_issues,
            "latest_release": s.latest_release,
            "pushed_at": s.pushed_at,
        }
        for s in stats
    ]
    upsert(session, RepoSnapshot, snapshot_rows, ["repo_id", "captured_on"])
    if stats:  # keep renames and archive status current
        session.execute(
            update(Repository),
            [
                {"github_id": s.github_id, "full_name": s.full_name, "archived": s.archived}
                for s in stats
            ],
        )

    metric_rows = _compute_metrics(session, today)
    upsert(session, RepoMetric, metric_rows, ["repo_id", "computed_on"])

    return {
        "discovered": len(discovered),
        "snapshotted": len(stats),
        "metrics": len(metric_rows),
        "anomalies": sum(row["is_anomaly"] for row in metric_rows),
    }


def _repo_row(repo: RepoInfo) -> dict[str, Any]:
    return {
        "github_id": repo.github_id,
        "node_id": repo.node_id,
        "full_name": repo.full_name,
        "description": repo.description,
        "homepage": repo.homepage,
        "language": repo.language,
        "topics": repo.topics,
        "license": repo.license,
        "created_on_github": repo.created_at,
        "archived": repo.archived,
    }


def _compute_metrics(session: Session, today: date) -> list[dict[str, Any]]:
    history: defaultdict[int, dict[date, int]] = defaultdict(dict)
    snapshots = session.execute(
        select(RepoSnapshot.repo_id, RepoSnapshot.captured_on, RepoSnapshot.stars).where(
            RepoSnapshot.captured_on.between(today - timedelta(days=HISTORY_DAYS), today)
        )
    )
    for repo_id, day, stars in snapshots:
        history[repo_id][day] = stars

    created = {
        repo_id: created_at
        for repo_id, created_at in session.execute(
            select(Repository.github_id, Repository.created_on_github)
        )
    }
    return [
        {
            "repo_id": repo_id,
            "computed_on": today,
            **asdict(compute_star_metrics(series, today, created[repo_id].date())),
        }
        for repo_id, series in history.items()
        if today in series
    ]


def main() -> int:
    settings = get_settings()
    today = datetime.now(UTC).date()
    with GitHubClient(settings.github_token) as client:
        return run_job(
            JOB_NAME, lambda session: run(session, client, settings, today), items_key="snapshotted"
        )


if __name__ == "__main__":
    sys.exit(main())
