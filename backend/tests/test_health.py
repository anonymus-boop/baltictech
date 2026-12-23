"""Health check tests. These need a real Postgres (DATABASE_URL) migrated to head."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from baltictech.api.main import app
from baltictech.db.session import get_engine

ALEMBIC_INI = Path(__file__).parents[1] / "alembic.ini"


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health_ok_when_database_is_migrated_to_head(client: TestClient) -> None:
    head = ScriptDirectory.from_config(Config(str(ALEMBIC_INI))).get_current_head()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok", "migration": head}


def test_health_returns_503_without_leaking_details_when_database_is_down(
    client: TestClient,
) -> None:
    # Port 1 refuses connections immediately, so this fails fast without network access.
    dead_engine = create_engine(
        "postgresql+psycopg://user:hunter2@127.0.0.1:1/none", connect_args={"connect_timeout": 2}
    )
    app.dependency_overrides[get_engine] = lambda: dead_engine

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "unreachable", "migration": None}
    assert "hunter2" not in response.text
