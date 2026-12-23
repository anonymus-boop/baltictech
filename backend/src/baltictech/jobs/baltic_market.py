"""Baltic market job: official Eurostat statistics for Latvia, Lithuania and Estonia.

Run with:  python -m baltictech.jobs.baltic_market
Eurostat updates these yearly, so re-running is cheap and safe (upserts by country/code/year).
"""

import sys
from dataclasses import asdict
from datetime import UTC, date, datetime

from sqlalchemy.orm import Session

from baltictech.collectors.eurostat import EurostatClient
from baltictech.db.models import MarketStat
from baltictech.jobs.common import run_job, upsert

JOB_NAME = "baltic_market"
YEARS_BACK = 4  # a few years of history; Eurostat publishes with a 1-2 year delay


def run(session: Session, client: EurostatClient, today: date) -> dict[str, int]:
    since = today.year - YEARS_BACK
    stats = client.enterprises(since) + client.gdp_per_capita_pps(since)
    upsert(
        session, MarketStat, [asdict(s) for s in stats], ["country", "indicator", "code", "year"]
    )
    return {"stats": len(stats)}


def main() -> int:
    today = datetime.now(UTC).date()
    with EurostatClient() as client:
        return run_job(JOB_NAME, lambda session: run(session, client, today), items_key="stats")


if __name__ == "__main__":
    sys.exit(main())
