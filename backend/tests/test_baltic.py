"""Eurostat collector, Baltic job and API, using responses recorded from the real Eurostat API.

DB tests run inside a rolled-back transaction, so they never change real data.
"""

import json
import re
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from baltictech.api.main import app
from baltictech.collectors.eurostat import EurostatClient
from baltictech.core.auth import CurrentUser, current_user
from baltictech.db.models import MarketStat
from baltictech.db.session import get_engine, get_session
from baltictech.jobs.baltic_market import run

FIXTURES = Path(__file__).parent / "fixtures"
ENTERPRISES = json.loads((FIXTURES / "eurostat_enterprises.json").read_text("utf-8"))
GDP_PPS = json.loads((FIXTURES / "eurostat_gdp_pps.json").read_text("utf-8"))


def fake_eurostat() -> EurostatClient:
    def handler(request: httpx2.Request) -> httpx2.Response:
        body = ENTERPRISES if request.url.path.endswith("/sbs_ovw_act") else GDP_PPS
        return httpx2.Response(200, json=body)

    return EurostatClient(transport=httpx2.MockTransport(handler))


def test_enterprise_counts_are_decoded_and_aggregates_dropped() -> None:
    with fake_eurostat() as client:
        stats = client.enterprises(since_year=2023)

    by_key = {(s.code, s.country, s.year): s for s in stats}
    assert by_key[("Q8623", "LV", 2024)].value == 806  # dental practices in Latvia
    assert by_key[("M", "LT", 2024)].value == 49191
    assert by_key[("Q8623", "LV", 2024)].level == 4
    assert by_key[("M", "LV", 2024)].level == 0
    assert all(s.code != "B-S_X_O_S94" for s in stats)  # aggregate would double-count
    assert len(stats) == 2 * 3 * 2  # 2 real codes x 3 countries x 2 years


def test_purchasing_power_is_decoded() -> None:
    with fake_eurostat() as client:
        stats = client.gdp_per_capita_pps(since_year=2024)

    latest = {s.country: s.value for s in stats if s.year == 2025}
    assert latest == {"LV": 70, "LT": 87, "EE": 81}


@pytest.fixture
def session() -> Iterator[Session]:
    connection = get_engine().connect()
    transaction = connection.begin()
    db = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield db
    db.close()
    transaction.rollback()
    connection.close()


def test_job_is_safe_to_rerun(session: Session) -> None:
    with fake_eurostat() as client:
        first = run(session, client, date(2026, 12, 23))
        run(session, client, date(2026, 12, 23))

    # Only the fixture's years: a database with real data also holds older years.
    rows = session.scalar(
        select(func.count())
        .select_from(MarketStat)
        .where(MarketStat.code.in_(["M", "Q8623"]), MarketStat.year >= 2023)
    )
    assert first == {"stats": 18}  # 12 enterprise values + 6 purchasing-power values
    assert rows == 12  # upserted, not duplicated


def test_api_lists_sectors_searches_activities_and_needs_login(session: Session) -> None:
    with fake_eurostat() as client:
        run(session, client, date(2026, 12, 23))

    with TestClient(app) as anonymous:
        assert anonymous.get("/baltic/activities").status_code == 401

    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[current_user] = lambda: CurrentUser(id="test-user")
    try:
        with TestClient(app) as client:
            sectors = client.get("/baltic/activities").json()
            dental = client.get("/baltic/activities", params={"q": "dental"}).json()
            power = client.get("/baltic/purchasing-power").json()
    finally:
        app.dependency_overrides.clear()

    assert "M" in {s["code"] for s in sectors}
    assert all(s["level"] == 0 for s in sectors)
    # Real data also matches the broader "Medical and dental practice activities" group.
    dental_practices = next(a for a in dental if a["code"] == "Q8623")
    assert dental_practices["enterprises"] == {"LV": 806, "LT": 1707, "EE": 474}
    # Whole-word start only: "dental" must not match "incidental".
    assert all(re.search(r"\bdental", a["label"], re.IGNORECASE) for a in dental)
    assert power == {"year": 2025, "index": {"LV": 70, "LT": 87, "EE": 81}}
