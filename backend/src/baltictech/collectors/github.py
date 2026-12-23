"""GitHub collector.

- REST search finds new repositories that are gaining stars fast.
- GraphQL fetches today's numbers for every tracked repo, 100 per request.

It only fetches and parses. Storing and scoring happen in jobs/github_daily.py.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from types import TracebackType
from typing import Any, Self

import httpx2
import structlog

log = structlog.get_logger()

API_URL = "https://api.github.com"
PAGE_SIZE = 100
MAX_SEARCH_PAGES = 10  # GitHub returns at most 1,000 search results
RETRYABLE_STATUS = {429, 500, 502, 503, 504}
MAX_RETRY_WAIT = 60.0

SNAPSHOT_QUERY = """
query($ids: [ID!]!) {
  nodes(ids: $ids) {
    ... on Repository {
      databaseId
      nameWithOwner
      stargazerCount
      forkCount
      isArchived
      pushedAt
      issues(states: OPEN) { totalCount }
      latestRelease { tagName }
    }
  }
}
"""


class GitHubError(Exception):
    pass


@dataclass(frozen=True)
class RepoInfo:
    github_id: int
    node_id: str
    full_name: str
    description: str | None
    homepage: str | None
    language: str | None
    topics: list[str]
    license: str | None
    created_at: datetime
    archived: bool


@dataclass(frozen=True)
class RepoStats:
    github_id: int
    full_name: str
    stars: int
    forks: int
    open_issues: int
    archived: bool
    pushed_at: datetime | None
    latest_release: str | None


def _parse_time(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


class GitHubClient:
    def __init__(
        self,
        token: str | None,
        *,
        transport: httpx2.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        max_attempts: int = 3,
    ) -> None:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "baltictech-collector",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._http = httpx2.Client(
            base_url=API_URL, headers=headers, timeout=30.0, transport=transport
        )
        self._sleep = sleep
        self._max_attempts = max_attempts

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self._http.close()

    def search_new_repos(
        self, created_since: date, min_stars: int, max_pages: int
    ) -> list[RepoInfo]:
        """Repos created on/after `created_since` with at least `min_stars`, most stars first."""
        if not 1 <= max_pages <= MAX_SEARCH_PAGES:
            raise ValueError(f"max_pages must be 1..{MAX_SEARCH_PAGES}")
        query = f"created:>={created_since.isoformat()} stars:>={min_stars} archived:false"
        repos: list[RepoInfo] = []
        for page in range(1, max_pages + 1):
            body = self._request(
                "GET",
                "/search/repositories",
                params={
                    "q": query,
                    "sort": "stars",
                    "order": "desc",
                    "per_page": PAGE_SIZE,
                    "page": page,
                },
            )
            items = body["items"]
            repos.extend(self._parse_search_item(item) for item in items)
            if len(items) < PAGE_SIZE:
                break
        return repos

    def fetch_stats(self, node_ids: list[str]) -> list[RepoStats]:
        """Current numbers for the given repos. Deleted or private repos are skipped."""
        stats: list[RepoStats] = []
        for start in range(0, len(node_ids), PAGE_SIZE):
            batch = node_ids[start : start + PAGE_SIZE]
            body = self._request(
                "POST", "/graphql", json={"query": SNAPSHOT_QUERY, "variables": {"ids": batch}}
            )
            if body.get("data") is None:
                raise GitHubError(f"GraphQL error: {body.get('errors')}")
            nodes = body["data"]["nodes"]
            missing = sum(1 for node in nodes if not node)
            if missing:
                log.info("github_repos_not_found", count=missing)
            stats.extend(self._parse_node(node) for node in nodes if node)
        return stats

    def _request(self, method: str, url: str, **kwargs: Any) -> Any:
        for attempt in range(1, self._max_attempts + 1):
            last_attempt = attempt == self._max_attempts
            try:
                response = self._http.request(method, url, **kwargs)
            except httpx2.TransportError as exc:
                if last_attempt:
                    raise GitHubError(f"{method} {url}: {exc}") from exc
                self._sleep(2.0**attempt)
                continue

            if response.status_code < 400:
                return response.json()
            rate_limited = (
                response.status_code == 403 and response.headers.get("x-ratelimit-remaining") == "0"
            )
            if (response.status_code in RETRYABLE_STATUS or rate_limited) and not last_attempt:
                wait = self._retry_wait(response, attempt)
                log.warning("github_retry", status=response.status_code, wait=wait, url=url)
                self._sleep(wait)
                continue
            raise GitHubError(f"{method} {url}: HTTP {response.status_code}")
        raise AssertionError("unreachable")

    @staticmethod
    def _retry_wait(response: httpx2.Response, attempt: int) -> float:
        if retry_after := response.headers.get("retry-after"):
            return min(float(retry_after), MAX_RETRY_WAIT)
        if reset := response.headers.get("x-ratelimit-reset"):
            return min(max(float(reset) - time.time(), 1.0), MAX_RETRY_WAIT)
        return 2.0**attempt

    @staticmethod
    def _parse_search_item(item: dict[str, Any]) -> RepoInfo:
        license_ = item.get("license") or {}
        return RepoInfo(
            github_id=item["id"],
            node_id=item["node_id"],
            full_name=item["full_name"],
            description=item.get("description"),
            homepage=item.get("homepage") or None,
            language=item.get("language"),
            topics=item.get("topics") or [],
            license=license_.get("spdx_id"),
            created_at=datetime.fromisoformat(item["created_at"]),
            archived=item.get("archived", False),
        )

    @staticmethod
    def _parse_node(node: dict[str, Any]) -> RepoStats:
        release = node.get("latestRelease") or {}
        return RepoStats(
            github_id=node["databaseId"],
            full_name=node["nameWithOwner"],
            stars=node["stargazerCount"],
            forks=node["forkCount"],
            open_issues=node["issues"]["totalCount"],
            archived=node["isArchived"],
            pushed_at=_parse_time(node.get("pushedAt")),
            latest_release=release.get("tagName"),
        )
