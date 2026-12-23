"""Daily products job: US products from Show HN and YC, their pricing, and opportunity scores.

Run with:  python -m baltictech.jobs.products_daily
Pricing pages are checked a few dozen at a time (and re-checked monthly) to stay polite and fast.
"""

import sys
from dataclasses import asdict
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from baltictech.collectors.pricing import NO_PRICING, PricingChecker
from baltictech.collectors.products import SHARED_HOSTS, ProductSources, SignalIn, product_key
from baltictech.db.models import OpportunityScore, Product, ProductSignal
from baltictech.jobs.common import run_job, upsert
from baltictech.scoring.opportunity import SCORING_VERSION, score_product

JOB_NAME = "products_daily"
PRICING_CHECKS_PER_RUN = 25
PRICING_RECHECK = timedelta(days=30)


def run(
    session: Session, sources: ProductSources, pricing: PricingChecker, today: date
) -> dict[str, int]:
    signals = sources.show_hn() + sources.yc_b2b_us(since_year=today.year - 1)
    first_by_key: dict[str, SignalIn] = {}  # the first signal for a website names the product
    for signal in signals:
        if key := product_key(signal.website):
            first_by_key.setdefault(key, signal)
    upsert(
        session,
        Product,
        [
            {"key": k, "name": s.name[:200], "website": s.website, "description": s.description}
            for k, s in first_by_key.items()
        ],
        ["key"],
    )
    ids = {
        key: product_id
        for key, product_id in session.execute(
            select(Product.key, Product.id).where(Product.key.in_(list(first_by_key)))
        )
    }
    signal_rows = []
    for s in signals:
        key = product_key(s.website)
        if key in ids:
            row = asdict(s)
            for field in ("name", "website", "description"):
                del row[field]
            signal_rows.append({**row, "product_id": ids[key]})
    upsert(session, ProductSignal, signal_rows, ["source", "external_id"])

    checked = _check_pricing(session, pricing)
    scored = _score_all(session, today)
    return {
        "signals": len(signals),
        "products": len(first_by_key),
        "pricing_checked": checked,
        "scored": scored,
    }


def _check_pricing(session: Session, pricing: PricingChecker) -> int:
    now = datetime.now(UTC)
    due = session.scalars(
        select(Product)
        .where(
            or_(
                Product.pricing_checked_at.is_(None),
                Product.pricing_checked_at < now - PRICING_RECHECK,
            )
        )
        .order_by(Product.pricing_checked_at.nulls_first(), Product.id)
        .limit(PRICING_CHECKS_PER_RUN)
    ).all()
    for product in due:
        on_shared_host = product.key.split("/", 1)[0] in SHARED_HOSTS
        result = (
            NO_PRICING if on_shared_host or not product.website else pricing.check(product.website)
        )
        product.has_pricing_page = result.has_pricing_page
        product.price_monthly_usd = result.price_monthly_usd
        product.pricing_url = result.pricing_url
        product.pricing_checked_at = now
    session.flush()
    return len(due)


def _score_all(session: Session, today: date) -> int:
    hn_points: dict[int, int] = {}
    yc_year: dict[int, int] = {}
    for signal in session.scalars(select(ProductSignal)):
        if signal.source == "hackernews":
            hn_points[signal.product_id] = max(hn_points.get(signal.product_id, 0), signal.metric)
        elif signal.detail and signal.detail.rsplit(" ", 1)[-1].isdigit():
            yc_year[signal.product_id] = int(signal.detail.rsplit(" ", 1)[-1])

    rows = []
    for product in session.scalars(select(Product)):
        score = score_product(
            text=f"{product.name} {product.description or ''}",
            hn_points=hn_points.get(product.id),
            yc_batch_year=yc_year.get(product.id),
            current_year=today.year,
            pricing_checked=product.pricing_checked_at is not None,
            has_pricing_page=product.has_pricing_page,
            price_monthly_usd=product.price_monthly_usd,
        )
        rows.append(
            {
                "product_id": product.id,
                "scored_on": today,
                **asdict(score),
                "scoring_version": SCORING_VERSION,
            }
        )
    upsert(session, OpportunityScore, rows, ["product_id", "scored_on"])
    return len(rows)


def main() -> int:
    today = datetime.now(UTC).date()
    with ProductSources() as sources, PricingChecker() as pricing:
        return run_job(
            JOB_NAME, lambda session: run(session, sources, pricing, today), items_key="products"
        )


if __name__ == "__main__":
    sys.exit(main())
