"""GitHub client tests using responses recorded from the real API (tests/fixtures)."""

import json
from collections.abc import Callable
from datetime import date
from pathlib import Path

import httpx2
import pytest

from baltictech.collectors.github import GitHubClient, GitHubError

FIXTURES = Path(__file__).parent / "fixtures"
SEARCH = json.loads((FIXTURES / "github_search.json").read_text("utf-8"))
GRAPHQL = json.loads((FIXTURES / "github_graphql.json").read_text("utf-8"))

Handler = Callable[[httpx2.Request], httpx2.Response]


def make_client(handler: Handler, sleeps: list[float] | None = None) -> GitHubClient:
    record = sleeps.append if sleeps is not None else (lambda _: None)
    return GitHubClient("test-token", transport=httpx2.MockTransport(handler), sleep=record)


def test_search_parses_recorded_response_and_stops_on_last_page() -> None:
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(200, json=SEARCH)

    with make_client(handler) as client:
        repos = client.search_new_repos(date(2026, 11, 23), min_stars=100, max_pages=5)

    assert len(requests) == 1  # under 100 results, so no second page
    assert requests[0].headers["authorization"] == "Bearer test-token"
    assert requests[0].url.params["q"] == "created:>=2026-11-23 stars:>=100 archived:false"
    assert [r.full_name for r in repos] == ["walidboulanouar/freefall", "wrong-nebula/sculta"]
    assert repos[0].node_id == "R_kgDOWTsu2g"
    assert repos[0].created_at.tzinfo is not None


def test_search_rejects_more_pages_than_github_serves() -> None:
    client = make_client(lambda _: httpx2.Response(200, json=SEARCH))
    with client, pytest.raises(ValueError):
        client.search_new_repos(date(2026, 1, 1), min_stars=100, max_pages=11)


def test_fetch_stats_parses_graphql_and_skips_deleted_repos() -> None:
    body = {"data": {"nodes": [*GRAPHQL["data"]["nodes"], None]}}

    with make_client(lambda _: httpx2.Response(200, json=body)) as client:
        stats = client.fetch_stats(["a", "b", "deleted"])

    assert [s.full_name for s in stats] == ["walidboulanouar/freefall", "wrong-nebula/sculta"]
    assert (stats[0].stars, stats[0].open_issues, stats[0].latest_release) == (40202, 416, "v0.3.0")


def test_fetch_stats_sends_at_most_100_ids_per_request() -> None:
    batch_sizes: list[int] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        batch_sizes.append(len(json.loads(request.content)["variables"]["ids"]))
        return httpx2.Response(200, json={"data": {"nodes": []}})

    with make_client(handler) as client:
        client.fetch_stats([f"id{i}" for i in range(250)])

    assert batch_sizes == [100, 100, 50]


def test_server_errors_are_retried_with_backoff() -> None:
    responses = iter([httpx2.Response(502), httpx2.Response(200, json=SEARCH)])
    sleeps: list[float] = []

    with make_client(lambda _: next(responses), sleeps) as client:
        repos = client.search_new_repos(date(2026, 11, 23), min_stars=100, max_pages=1)

    assert len(repos) == 2
    assert sleeps == [2.0]


def test_rate_limit_waits_for_retry_after() -> None:
    responses = iter(
        [httpx2.Response(429, headers={"retry-after": "7"}), httpx2.Response(200, json=SEARCH)]
    )
    sleeps: list[float] = []

    with make_client(lambda _: next(responses), sleeps) as client:
        client.search_new_repos(date(2026, 11, 23), min_stars=100, max_pages=1)

    assert sleeps == [7.0]


def test_client_errors_fail_fast_without_retrying() -> None:
    calls: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        calls.append(request)
        return httpx2.Response(404)

    with make_client(handler) as client, pytest.raises(GitHubError, match="HTTP 404"):
        client.fetch_stats(["x"])

    assert len(calls) == 1


def test_graphql_errors_without_data_raise() -> None:
    body = {"errors": [{"message": "Bad credentials"}]}

    client = make_client(lambda _: httpx2.Response(200, json=body))
    with client, pytest.raises(GitHubError, match="Bad credentials"):
        client.fetch_stats(["x"])
