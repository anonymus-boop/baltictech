"""Baltic market endpoints: official Eurostat numbers for Latvia, Lithuania and Estonia."""

import re
from collections import defaultdict
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from baltictech.core.auth import current_user
from baltictech.db.models import MarketStat
from baltictech.db.session import get_session

router = APIRouter(prefix="/baltic", tags=["baltic"], dependencies=[Depends(current_user)])

SessionDep = Annotated[Session, Depends(get_session)]


class CountryValues(BaseModel):
    LV: float | None = None
    LT: float | None = None
    EE: float | None = None


class Activity(BaseModel):
    code: str
    label: str
    level: int
    year: int
    enterprises: CountryValues


class PurchasingPower(BaseModel):
    year: int
    index: CountryValues  # GDP per capita in PPS, EU = 100


def _latest_by_code(stats: list[MarketStat]) -> dict[str, dict[str, MarketStat]]:
    """For each code, the most recent row per country (countries can lag by a year)."""
    latest: dict[str, dict[str, MarketStat]] = defaultdict(dict)
    for stat in stats:
        current = latest[stat.code].get(stat.country)
        if current is None or stat.year > current.year:
            latest[stat.code][stat.country] = stat
    return latest


@router.get("/activities")
def activities(
    session: SessionDep,
    q: Annotated[str | None, Query(max_length=80)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[Activity]:
    """Number of enterprises per activity, most first in Latvia.

    Without `q`: the broad sectors. With `q` (English, e.g. "dental"): any matching activity.
    """
    stmt = select(MarketStat).where(MarketStat.indicator == "enterprises")
    if q:
        # \m = start of a word in Postgres regex, so "dental" doesn't match "incidental".
        stmt = stmt.where(MarketStat.label.regexp_match(r"\m" + re.escape(q), flags="i"))
    else:
        stmt = stmt.where(MarketStat.level == 0)

    result = []
    for code, by_country in _latest_by_code(list(session.scalars(stmt))).items():
        any_row = next(iter(by_country.values()))
        result.append(
            Activity(
                code=code,
                label=any_row.label,
                level=any_row.level,
                year=max(stat.year for stat in by_country.values()),
                enterprises=CountryValues(**{c: s.value for c, s in by_country.items()}),
            )
        )
    # Eurostat repeats some rows at two levels (C325 and C3250, same name and numbers): keep one.
    result.sort(key=lambda activity: len(activity.code))
    unique = {(a.label, a.enterprises.model_dump_json()): a for a in reversed(result)}
    deduped = sorted(unique.values(), key=lambda a: a.enterprises.LV or 0, reverse=True)
    return deduped[:limit]


@router.get("/purchasing-power")
def purchasing_power(session: SessionDep) -> PurchasingPower | None:
    """GDP per capita in purchasing power standards (EU = 100), latest year per country."""
    stats = list(
        session.scalars(select(MarketStat).where(MarketStat.indicator == "gdp_per_capita_pps"))
    )
    by_country = _latest_by_code(stats).get("TOTAL")
    if not by_country:
        return None
    return PurchasingPower(
        year=max(stat.year for stat in by_country.values()),
        index=CountryValues(**{c: s.value for c, s in by_country.items()}),
    )
