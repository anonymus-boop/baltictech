"""Opportunity score v1: how promising a US product looks as a Baltic alternative.

Every point comes with a plain-English reason, so the ranking is explainable. Max 80 for now:
the fourth part, "Baltic gap" (20 points), needs competitor research and arrives in M5.
"""

import math
import re
from dataclasses import dataclass

SCORING_VERSION = 1

# Products that talk to customers or non-technical staff need their language: high value.
NEEDS_LOCAL_LANGUAGE = re.compile(
    r"\b(support|customer|invoic|accounting|bookkeep|tax|payroll|hr\b|hiring|recruit|crm|sales|"
    r"booking|appointment|schedul|legal|contract|complian|voice|call|phone|receptionist|"
    r"restaurant|clinic|dental|patient|school|student|real estate|propert|insurance|email|"
    r"marketing|chat|front desk|healthcare)\w*",  # \w*: quote the whole word, not the stem
    re.I,
)
# Developers mostly work in English, so a Latvian version adds little.
DEVELOPER_TOOL = re.compile(
    r"\b(developer|api\b|sdk|cli\b|framework|open[- ]source|database|kubernetes|infrastructure|"
    r"devops|compiler|gpu|code|coding)\w*",
    re.I,
)


@dataclass(frozen=True)
class Score:
    momentum: int
    commercial: int
    localization_need: int
    total: int
    reasons: list[str]


def score_product(
    *,
    text: str,
    hn_points: int | None,
    yc_batch_year: int | None,
    current_year: int,
    pricing_checked: bool,
    has_pricing_page: bool | None,
    price_monthly_usd: float | None,
) -> Score:
    reasons: list[str] = []

    # Momentum (max 30): attention from real people, or a fresh YC batch.
    # 100 points -> 16, 300 -> 20, 1000+ -> 24: attention alone shouldn't outrank a funded company.
    hn = min(24, round(8 * math.log10(hn_points))) if hn_points and hn_points >= 10 else 0
    yc = 0
    if yc_batch_year is not None:
        yc = 20 if yc_batch_year >= current_year else 14 if yc_batch_year == current_year - 1 else 0
    momentum = max(hn, yc)
    if hn_points:
        reasons.append(f"{hn_points} points on Show HN")
    if yc_batch_year is not None:
        reasons.append(f"YC company, {yc_batch_year} batch")

    # Commercial (max 25): does it visibly charge money?
    commercial = 0
    if not pricing_checked:
        reasons.append("Pricing not checked yet")
    elif has_pricing_page and price_monthly_usd is not None:
        commercial = 25
        reasons.append(f"Public plans from ${price_monthly_usd:g}/month")
    elif has_pricing_page:
        commercial = 10
        reasons.append("Has a pricing page, but no readable price")
    else:
        reasons.append("No pricing page found")

    # Localization need (max 25): would Baltic customers want it in their language?
    customer_facing = NEEDS_LOCAL_LANGUAGE.search(text)
    developer_tool = DEVELOPER_TOOL.search(text)
    if customer_facing and developer_tool:
        localization = 12
        reasons.append(
            f"Mixed signals ('{customer_facing.group(0)}', '{developer_tool.group(0)}'): "
            "needs a closer look"
        )
    elif customer_facing:
        localization = 25
        reasons.append(
            f"Used by customers or staff in their own language ('{customer_facing.group(0)}')"
        )
    elif developer_tool:
        localization = 5
        reasons.append("Developer tool: developers mostly work in English")
    else:
        localization = 12
        reasons.append("Audience unclear from the description")

    return Score(
        momentum=momentum,
        commercial=commercial,
        localization_need=localization,
        total=momentum + commercial + localization,
        reasons=reasons,
    )
