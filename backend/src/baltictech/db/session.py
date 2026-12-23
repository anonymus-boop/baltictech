from functools import lru_cache

from sqlalchemy import Engine, create_engine

from baltictech.core.config import get_settings


@lru_cache
def get_engine() -> Engine:
    # pre_ping: Neon suspends idle computes, so check a pooled connection before using it.
    return create_engine(
        get_settings().sqlalchemy_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )
