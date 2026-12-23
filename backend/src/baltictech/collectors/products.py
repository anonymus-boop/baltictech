"""US product signals: Show HN launches (Hacker News) and new YC companies.

Both are free and need no key. YC data comes from yc-oss, an unofficial mirror of YC's public
directory (credited in the UI).
"""

import time
from dataclasses import dataclass
from datetime import UTC, datetime
from types import TracebackType
from typing import Any, Self
from urllib.parse import urlsplit

import httpx2

HN_SEARCH_URL = "https://hn.algolia.com/api/v1/search"
YC_COMPANIES_URL = "https://yc-oss.github.io/api/companies/all.json"
HN_MAX_PAGES = 5
CODE_HOSTS = {"github.com", "gitlab.com"}
# App stores and extension stores host many products: the path identifies the product.
LISTING_HOSTS = {
    "chromewebstore.google.com",
    "chrome.google.com",
    "apps.apple.com",
    "play.google.com",
    "addons.mozilla.org",
    "marketplace.visualstudio.com",
}
SHARED_HOSTS = CODE_HOSTS | LISTING_HOSTS  # no own pricing page to check


@dataclass(frozen=True)
class SignalIn:
    source: str  # hackernews | yc
    external_id: str
    name: str
    website: str
    description: str | None
    url: str
    title: str
    metric: int
    detail: str | None
    observed_at: datetime


def product_key(website: str) -> str | None:
    """One key per product: the website host, or owner/repo for code hosts like GitHub."""
    parts = urlsplit(website if "://" in website else f"https://{website}")
    host = (parts.hostname or "").lower().removeprefix("www.")
    if "." not in host or " " in host:  # not a real website
        return None
    if host in CODE_HOSTS:
        owner_repo = [p for p in parts.path.split("/") if p][:2]
        return f"{host}/{'/'.join(owner_repo).lower()}" if len(owner_repo) == 2 else None
    if host in LISTING_HOSTS:
        path = parts.path.rstrip("/").lower()
        return f"{host}{path}"[:300] if path else None
    return host


class ProductSources:
    def __init__(self, transport: httpx2.BaseTransport | None = None) -> None:
        self._http = httpx2.Client(timeout=60.0, transport=transport, follow_redirects=True)

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._http.close()

    def show_hn(self, days: int = 30, min_points: int = 100) -> list[SignalIn]:
        """Show HN posts with a link and at least `min_points` in the last `days`."""
        since = int(time.time()) - days * 86_400
        signals: list[SignalIn] = []
        for page in range(HN_MAX_PAGES):
            body = self._get(
                HN_SEARCH_URL,
                params={
                    "tags": "show_hn",
                    "numericFilters": f"points>={min_points},created_at_i>={since}",
                    "hitsPerPage": 100,
                    "page": page,
                },
            )
            for hit in body["hits"]:
                key = product_key(hit["url"]) if hit.get("url") else None
                if key is None:  # text-only posts have no product to look at
                    continue
                title = hit["title"].removeprefix("Show HN:").strip()
                host = key.split("/", 1)[0]
                if host in LISTING_HOSTS:
                    name = title[:60]  # the store's URL says nothing readable about the product
                elif host in CODE_HOSTS:
                    name = key.split("/", 1)[1]  # owner/repo
                else:
                    name = key
                signals.append(
                    SignalIn(
                        source="hackernews",
                        external_id=str(hit["objectID"]),
                        name=name,
                        website=hit["url"],
                        description=title,
                        url=f"https://news.ycombinator.com/item?id={hit['objectID']}",
                        title=title,
                        metric=int(hit["points"]),
                        detail=None,
                        observed_at=datetime.fromtimestamp(hit["created_at_i"], UTC),
                    )
                )
            if page >= body["nbPages"] - 1:
                break
        return signals

    def yc_b2b_us(self, since_year: int) -> list[SignalIn]:
        """Active US B2B companies from YC batches in `since_year` or later."""
        now = datetime.now(UTC)
        signals = []
        for company in self._get(YC_COMPANIES_URL):
            batch = company.get("batch") or ""
            year = batch.rsplit(" ", 1)[-1]
            if not (
                company.get("industry") == "B2B"
                and company.get("status") == "Active"
                and year.isdigit()
                and int(year) >= since_year
                and "USA" in (company.get("all_locations") or "")
                and company.get("website")
            ):
                continue
            signals.append(
                SignalIn(
                    source="yc",
                    external_id=company["slug"],
                    name=company["name"],
                    website=company["website"],
                    description=company.get("one_liner"),
                    url=f"https://www.ycombinator.com/companies/{company['slug']}",
                    title=company.get("one_liner") or company["name"],
                    metric=int(company.get("team_size") or 0),
                    detail=batch,
                    observed_at=now,
                )
            )
        return signals

    def _get(self, url: str, params: dict[str, Any] | None = None) -> Any:
        response = self._http.get(url, params=params)
        response.raise_for_status()
        return response.json()
