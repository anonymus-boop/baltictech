import pytest

from baltictech.core.config import Settings


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("postgresql://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("postgres://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
        ("postgresql+psycopg://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
    ],
)
def test_sqlalchemy_url_uses_psycopg3_driver(raw: str, expected: str) -> None:
    assert Settings(database_url=raw).sqlalchemy_url == expected
