"""Product collectors, pricing checker and scoring. HN and YC data recorded from the real APIs."""

import json
from pathlib import Path

import httpx2
import pytest

from baltictech.collectors.pricing import PricingChecker, find_prices, find_pricing_link
from baltictech.collectors.products import ProductSources, product_key
from baltictech.scoring.opportunity import score_product

FIXTURES = Path(__file__).parent / "fixtures"
HN = json.loads((FIXTURES / "hn_show.json").read_text("utf-8"))
YC = json.loads((FIXTURES / "yc_companies.json").read_text("utf-8"))


@pytest.mark.parametrize(
    ("website", "key"),
    [
        ("https://www.Stormy.ai/pricing", "stormy.ai"),
        ("stormy.ai", "stormy.ai"),
        ("https://github.com/Owner/Repo/tree/main", "github.com/owner/repo"),
        ("https://github.com/owner", None),
        (
            "https://chromewebstore.google.com/detail/finder/abc/",
            "chromewebstore.google.com/detail/finder/abc",
        ),
        ("not a url", None),
    ],
)
def test_product_key_gives_one_key_per_product(website: str, key: str | None) -> None:
    assert product_key(website) == key


def sources() -> ProductSources:
    def handler(request: httpx2.Request) -> httpx2.Response:
        body = (
            {**HN, "nbPages": 1} if "algolia" in request.url.host else YC
        )  # one page, like real use
        return httpx2.Response(200, json=body)

    return ProductSources(transport=httpx2.MockTransport(handler))


def test_show_hn_posts_become_signals() -> None:
    with sources() as client:
        signals = client.show_hn()

    assert len(signals) == len(HN["hits"])
    first = signals[0]
    assert first.name == "tinysfo.com"
    assert not first.title.startswith("Show HN")
    assert first.metric == HN["hits"][0]["points"]


def test_yc_keeps_only_active_us_b2b_companies() -> None:
    with sources() as client:
        signals = client.yc_b2b_us(since_year=2025)

    assert {s.name for s in signals} == {
        "MSPilot",
        "Stormy",
        "Overstand Labs",
    }  # not the Industrials one
    assert all(s.detail and s.detail.endswith(("2025", "2026")) for s in signals)


def test_prices_and_pricing_links_are_read_from_html() -> None:
    html = '<a href="/pricing">Pricing</a> Pro $29/month, Team $99 per user, Free $0/mo'
    assert find_prices(html) == [29.0, 99.0]
    assert find_pricing_link(html, "https://acme.com/") == "https://acme.com/pricing"
    assert find_pricing_link('<a href="https://evil.com/pricing">', "https://acme.com/") is None


def checker(pages: dict[str, tuple[int, str]], public: bool = True) -> PricingChecker:
    def handler(request: httpx2.Request) -> httpx2.Response:
        status, body = pages.get(str(request.url), (404, ""))
        return httpx2.Response(status, text=body, headers={"content-type": "text/html"})

    return PricingChecker(transport=httpx2.MockTransport(handler), is_public=lambda _: public)


def test_pricing_page_is_followed_and_cheapest_price_kept() -> None:
    pages = {
        "https://acme.com/": (200, '<a href="/pricing">Pricing</a>'),
        "https://acme.com/pricing": (200, "Starter $19/month · Pro $49/month"),
    }
    with checker(pages) as c:
        result = c.check("https://acme.com/")

    assert (result.has_pricing_page, result.price_monthly_usd) == (True, 19.0)
    assert result.pricing_url == "https://acme.com/pricing"


def test_spa_answering_every_url_is_not_a_pricing_page() -> None:
    page = (200, "<div id=root></div>")
    with checker({"https://app.com/": page, "https://app.com/pricing": page}) as c:
        assert c.check("https://app.com/").has_pricing_page is False


def test_private_addresses_are_never_fetched() -> None:
    with checker({"http://10.0.0.1/": (200, "$5/month")}, public=False) as c:
        assert c.check("http://10.0.0.1/").has_pricing_page is False


def test_score_explains_every_part() -> None:
    score = score_product(
        text="AI receptionist that answers customer calls",
        hn_points=None,
        yc_batch_year=2026,
        current_year=2026,
        pricing_checked=True,
        has_pricing_page=True,
        price_monthly_usd=49.0,
    )
    assert (score.momentum, score.commercial, score.localization_need) == (20, 25, 25)
    assert score.total == 70
    assert "Public plans from $49/month" in score.reasons


def test_developer_tools_and_hype_score_lower() -> None:
    score = score_product(
        text="Open-source CLI for developers",
        hn_points=400,
        yc_batch_year=None,
        current_year=2026,
        pricing_checked=False,
        has_pricing_page=None,
        price_monthly_usd=None,
    )
    assert score.momentum == 21  # capped: attention alone doesn't win
    assert score.localization_need == 5
    assert "Pricing not checked yet" in score.reasons


def test_reason_quotes_the_whole_word() -> None:
    score = score_product(
        text="AI Property Management",
        hn_points=None,
        yc_batch_year=None,
        current_year=2026,
        pricing_checked=False,
        has_pricing_page=None,
        price_monthly_usd=None,
    )
    assert any("('Property')" in reason for reason in score.reasons)
