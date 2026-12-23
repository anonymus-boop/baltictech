from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """App settings, read from environment variables or backend/.env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    app_env: Literal["dev", "test", "prod"] = "dev"
    log_level: str = "INFO"

    # GitHub collector. Without a token, search is limited to 10 requests/min.
    github_token: str | None = None
    github_discovery_days: int = 30  # look for repos created in this window
    github_min_stars: int = 100
    github_max_pages: int = 5  # 100 repos per page; GitHub search caps at 10 pages

    @property
    def sqlalchemy_url(self) -> str:
        # Plain postgresql:// makes SQLAlchemy look for psycopg2; we use psycopg 3.
        for prefix in ("postgresql://", "postgres://"):
            if self.database_url.startswith(prefix):
                return "postgresql+psycopg://" + self.database_url.removeprefix(prefix)
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
