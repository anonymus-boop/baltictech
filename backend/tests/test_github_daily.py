"""Daily job + API end to end, against a real Postgres, with recorded GitHub responses.

Each test runs inside a transaction that is rolled back, on a far-future date, so it never
changes real data even when DATABASE_URL points at a live database.
"""

import json
from collections.abc import Iterator
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from baltictech.api.main import app
from baltictech.collectors.github import GitHubClient
from baltictech.core.auth import CurrentUser, current_user
from baltictech.core.config import Settings
from baltictech.db.models import RepoMetric, RepoSnapshot
from baltictech.db.session import get_engine, get_session
from baltictech.jobs.github_daily import run

FIXTURES = Path(__file__).parent / "fixtures"
SEARCH = json.loads((FIXTURES / "github_search.json").read_text("utf-8"))
GRAPHQL = json.loads((FIXTURES / "github_graphql.json").read_text("utf-8"))

FREEFALL, SCULTA = (item["id"] for item in SEARCH["items"])
DAY_1 = date(2099, 1, 1)
SETTINGS = Settings(database_url="unused-by-run", github_min_stars=100, github_max_pages=1)


@pytest.fixture
def session() -> Iterator[Session]:
    connection = get_engine().connect()
    transaction = connection.begin()
    db = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield db
    db.close()
    transaction.rollback()
    connection.close()


def fake_github(freefall_stars: int, sculta_stars: int) -> GitHubClient:
    """Recorded responses, with star counts we control. Unknown repos come back as null."""
    nodes_by_id: dict[str, dict[str, Any]] = {}
    for item, node, stars in zip(
        SEARCH["items"], GRAPHQL["data"]["nodes"], (freefall_stars, sculta_stars), strict=True
    ):
        nodes_by_id[item["node_id"]] = {**node, "stargazerCount": stars}

    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/search/repositories":
            return httpx2.Response(200, json=SEARCH)
        ids = json.loads(request.content)["variables"]["ids"]
        return httpx2.Response(200, json={"data": {"nodes": [nodes_by_id.get(i) for i in ids]}})

    return GitHubClient(None, transport=httpx2.MockTransport(handler))


def run_days(session: Session, days: int) -> None:
    """Freefall gains 100 stars a day; sculta stays flat."""
    for offset in range(days):
        with fake_github(1000 + 100 * offset, 500) as client:
            run(session, client, SETTINGS, DAY_1 + timedelta(days=offset))


def test_a_week_of_snapshots_gives_real_seven_day_velocity(session: Session) -> None:
    run_days(session, 8)
    last_day = DAY_1 + timedelta(days=7)

    metrics = {
        m.repo_id: m
        for m in session.scalars(select(RepoMetric).where(RepoMetric.computed_on == last_day))
    }

    assert (metrics[FREEFALL].stars_7d, metrics[FREEFALL].stars_per_day) == (700, 100.0)
    assert not metrics[FREEFALL].estimated
    assert metrics[SCULTA].stars_7d == 0


def test_rerunning_the_same_day_updates_instead_of_duplicating(session: Session) -> None:
    with fake_github(1000, 500) as client:
        run(session, client, SETTINGS, DAY_1)
    with fake_github(1100, 500) as client:
        counts = run(session, client, SETTINGS, DAY_1)

    snapshots = session.scalars(
        select(RepoSnapshot).where(
            RepoSnapshot.repo_id == FREEFALL, RepoSnapshot.captured_on == DAY_1
        )
    ).all()

    assert [s.stars for s in snapshots] == [1100]
    assert counts["discovered"] == 2


def test_api_serves_the_latest_day(session: Session) -> None:
    run_days(session, 8)
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[current_user] = lambda: CurrentUser(id="test-user")
    try:
        with TestClient(app) as client:
            trending = client.get("/github/trending", params={"limit": 2}).json()
            languages = client.get("/github/trends", params={"by": "language"}).json()
            anomalies = client.get("/github/anomalies")
            overview = client.get("/github/overview").json()
    finally:
        app.dependency_overrides.clear()

    assert [r["full_name"] for r in trending] == ["walidboulanouar/freefall", "wrong-nebula/sculta"]
    assert trending[0]["computed_on"] == "2099-01-08"
    assert {g["name"] for g in languages} >= {"Python", "Rust"}
    assert anomalies.status_code == 200
    assert overview["latest_day"] == "2099-01-08"
    assert (overview["scored_repos"], overview["estimated_repos"]) == (2, 0)
