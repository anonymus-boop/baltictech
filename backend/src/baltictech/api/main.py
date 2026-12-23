from typing import Annotated, Literal

import structlog
from fastapi import Depends, FastAPI, Response, status
from pydantic import BaseModel
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from baltictech.api import baltic, github, products
from baltictech.core.config import get_settings
from baltictech.core.logging import configure_logging
from baltictech.db.session import get_engine

log = structlog.get_logger()


class Health(BaseModel):
    status: Literal["ok", "error"]
    database: Literal["ok", "unreachable", "not_migrated"]
    migration: str | None = None


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level, json=settings.app_env == "prod")
    app = FastAPI(title="BalticTech API", version="0.1.0")
    app.include_router(github.router)
    app.include_router(baltic.router)
    app.include_router(products.router)

    @app.get("/health", responses={503: {"model": Health}})
    def health(response: Response, engine: Annotated[Engine, Depends(get_engine)]) -> Health:
        try:
            with engine.connect() as conn:
                has_table = conn.execute(
                    text("SELECT to_regclass('public.alembic_version') IS NOT NULL")
                ).scalar_one()
                revision = (
                    conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
                    if has_table
                    else None
                )
        except SQLAlchemyError:
            # Full error goes to the logs only; the response doesn't leak connection details.
            log.exception("health_check_failed")
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            return Health(status="error", database="unreachable")

        if revision is None:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            return Health(status="error", database="not_migrated")
        return Health(status="ok", database="ok", migration=revision)

    return app


app = create_app()
