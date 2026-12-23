"""Finds a product's pricing page and its cheapest paid monthly price, politely and safely.

- Respects robots.txt.
- Only fetches public internet addresses, on every redirect too (no requests to private networks).
- Reads at most 1 MB per page, with short timeouts.
Many pricing pages are rendered by JavaScript or say "contact sales": then the price stays unknown.
"""

import ipaddress
import re
import socket
from collections.abc import Callable
from dataclasses import dataclass
from types import TracebackType
from typing import Self
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import httpx2

USER_AGENT = "BalticTechResearchBot/0.1 (portfolio project; reads public pricing pages)"
MAX_BYTES = 1_000_000
# "$29/month", "$29 per user", "$9.99 / mo"
PRICE = re.compile(r"\$\s?(\d{1,4}(?:\.\d{1,2})?)\s*(?:/|per)\s*(?:mo\b|month|user|seat)", re.I)
PRICING_LINK = re.compile(r"""href=["']([^"'#]*(?:pricing|plans)[^"'#]*)["']""", re.I)
MENTIONS_PRICING = re.compile(
    r"\b(pricing|per month|/month|/mo\b|billed (?:monthly|annually))", re.I
)


def _same_site(url: str, site_url: str) -> bool:
    host = (urlsplit(url).hostname or "").removeprefix("www.")
    site = (urlsplit(site_url).hostname or "").removeprefix("www.")
    return host == site or host.endswith(f".{site}")


@dataclass(frozen=True)
class PricingResult:
    has_pricing_page: bool
    price_monthly_usd: float | None
    pricing_url: str | None


NO_PRICING = PricingResult(has_pricing_page=False, price_monthly_usd=None, pricing_url=None)


def find_prices(html: str) -> list[float]:
    return [price for price in map(float, PRICE.findall(html)) if price > 0]


def find_pricing_link(html: str, page_url: str) -> str | None:
    """First link to a pricing/plans page on the same site."""
    site = urlsplit(page_url).hostname
    for href in PRICING_LINK.findall(html):
        url = urljoin(page_url, href)
        if urlsplit(url).hostname == site:
            return url
    return None


def is_public_host(host: str) -> bool:
    try:
        addresses = {info[4][0] for info in socket.getaddrinfo(host, None)}
    except (socket.gaierror, UnicodeError):
        return False
    return bool(addresses) and all(ipaddress.ip_address(a).is_global for a in addresses)


class BlockedHostError(Exception):
    pass


class PricingChecker:
    def __init__(
        self,
        transport: httpx2.BaseTransport | None = None,
        is_public: Callable[[str], bool] = is_public_host,
    ) -> None:
        def block_private(request: httpx2.Request) -> None:
            if request.url.scheme not in ("http", "https") or not is_public(request.url.host):
                raise BlockedHostError(request.url.host)

        self._http = httpx2.Client(
            timeout=8.0,
            transport=transport,
            follow_redirects=True,
            max_redirects=5,
            headers={"User-Agent": USER_AGENT},
            event_hooks={"request": [block_private]},  # runs for every redirect hop too
        )
        self._robots: dict[str, RobotFileParser] = {}

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._http.close()

    def check(self, website: str) -> PricingResult:
        home = self._fetch(website)
        if home is None:
            return NO_PRICING
        home_url, home_html = home
        if prices := find_prices(home_html):  # some sites show plans on the homepage
            return PricingResult(True, min(prices), home_url)

        link = find_pricing_link(home_html, home_url)
        page = self._fetch(link or urljoin(home_url, "/pricing"))
        if page is None:
            return NO_PRICING
        final_url, html = page
        if not _same_site(final_url, home_url):  # e.g. redirected to a login page elsewhere
            return NO_PRICING
        prices = find_prices(html)
        # A guessed /pricing URL must really be about pricing: many single-page apps
        # answer every address with their homepage.
        if link is None and not prices and not MENTIONS_PRICING.search(html):
            return NO_PRICING
        return PricingResult(True, min(prices) if prices else None, final_url)

    def _fetch(self, url: str) -> tuple[str, str] | None:
        """(final URL, HTML) for a 200 HTML response that robots.txt allows; otherwise None."""
        if not self._allowed(url):
            return None
        try:
            with self._http.stream("GET", url) as response:
                if response.status_code != 200 or "html" not in response.headers.get(
                    "content-type", ""
                ):
                    return None
                body = b""
                for chunk in response.iter_bytes():
                    body += chunk
                    if len(body) > MAX_BYTES:
                        break
                return str(response.url), body[:MAX_BYTES].decode("utf-8", errors="replace")
        except (httpx2.HTTPError, BlockedHostError):
            return None

    def _allowed(self, url: str) -> bool:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in self._robots:
            parser = RobotFileParser()
            try:
                response = self._http.get(f"{origin}/robots.txt")
                parser.parse(response.text.splitlines() if response.status_code == 200 else [])
            except (httpx2.HTTPError, BlockedHostError):
                return False
            self._robots[origin] = parser
        return self._robots[origin].can_fetch(USER_AGENT, url)
