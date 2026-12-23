"""Opportunity ranking: US products scored as possible Baltic alternatives (latest day)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from baltictech.core.auth import current_user
from baltictech.db.models import OpportunityScore, Product, ProductSignal
from baltictech.db.session import get_session

router = APIRouter(prefix="/products", tags=["products"], dependencies=[Depends(current_user)])

SessionDep = Annotated[Session, Depends(get_session)]


class RankedProduct(BaseModel):
    name: str
    website: str | None
    description: str | None
    hn_points: int | None
    hn_url: str | None
    yc_batch: str | None
    yc_url: str | None
    pricing_checked: bool
    price_monthly_usd: float | None
    pricing_url: str | None
    total: int
    max_total: int  # 80 until the Baltic gap part (M5) exists
    momentum: int
    commercial: int
    localization_need: int
    reasons: list[str]


@router.get("/ranking")
def ranking(
    session: SessionDep, limit: Annotated[int, Query(ge=1, le=100)] = 50
) -> list[RankedProduct]:
    """Highest opportunity score first. Every score lists the reasons behind it."""
    day = session.scalar(select(func.max(OpportunityScore.scored_on)))
    if day is None:
        return []
    rows = session.execute(
        select(Product, OpportunityScore)
        .join(OpportunityScore, OpportunityScore.product_id == Product.id)
        .where(OpportunityScore.scored_on == day)
        .order_by(OpportunityScore.total.desc(), Product.id)
        .limit(limit)
    ).all()

    signals: dict[int, dict[str, ProductSignal]] = {}
    ids = [product.id for product, _ in rows]
    for signal in session.scalars(select(ProductSignal).where(ProductSignal.product_id.in_(ids))):
        best = signals.setdefault(signal.product_id, {}).get(signal.source)
        if best is None or signal.metric > best.metric:
            signals[signal.product_id][signal.source] = signal

    result = []
    for product, score in rows:
        hn = signals.get(product.id, {}).get("hackernews")
        yc = signals.get(product.id, {}).get("yc")
        result.append(
            RankedProduct(
                name=product.name,
                website=product.website,
                description=product.description,
                hn_points=hn.metric if hn else None,
                hn_url=hn.url if hn else None,
                yc_batch=yc.detail if yc else None,
                yc_url=yc.url if yc else None,
                pricing_checked=product.pricing_checked_at is not None,
                price_monthly_usd=product.price_monthly_usd,
                pricing_url=product.pricing_url,
                total=score.total,
                max_total=80,
                momentum=score.momentum,
                commercial=score.commercial,
                localization_need=score.localization_need,
                reasons=score.reasons,
            )
        )
    return result
