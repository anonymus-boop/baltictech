"""Auth tests. A locally generated Ed25519 key stands in for Better Auth's signing key."""

import time
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Annotated, Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from baltictech.api.main import app
from baltictech.core.auth import CurrentUser, current_user, get_jwks_client, require_role
from baltictech.core.config import get_settings

SIGNING_KEY = Ed25519PrivateKey.generate()
ATTACKER_KEY = Ed25519PrivateKey.generate()


class FakeJWKS:
    """What PyJWKClient returns after fetching the dashboard's public keys."""

    def get_signing_key_from_jwt(self, token: str) -> Any:
        return SimpleNamespace(key=SIGNING_KEY.public_key())


def make_token(key: Ed25519PrivateKey = SIGNING_KEY, **overrides: Any) -> str:
    settings = get_settings()
    now = int(time.time())
    claims: dict[str, Any] = {
        "sub": "user-1",
        "email": "anna@example.lv",
        "role": "viewer",
        "iss": settings.auth_issuer,
        "aud": settings.auth_audience,
        "iat": now,
        "exp": now + 900,
    }
    claims.update(overrides)
    claims = {name: value for name, value in claims.items() if value is not None}
    return jwt.encode(claims, key, algorithm="EdDSA")


# A tiny app so these tests don't need a database.
probe = FastAPI()


@probe.get("/me")
def me(user: Annotated[CurrentUser, Depends(current_user)]) -> CurrentUser:
    return user


@probe.get("/admin-only")
def admin_only(user: Annotated[CurrentUser, Depends(require_role("admin"))]) -> CurrentUser:
    return user


probe.dependency_overrides[get_jwks_client] = FakeJWKS


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(probe) as test_client:
        yield test_client


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_valid_token_identifies_the_user(client: TestClient) -> None:
    response = client.get("/me", headers=bearer(make_token()))

    assert response.status_code == 200
    assert response.json() == {"id": "user-1", "email": "anna@example.lv", "role": "viewer"}


def test_missing_token_is_rejected(client: TestClient) -> None:
    response = client.get("/me")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "token",
    [
        pytest.param(make_token(key=ATTACKER_KEY), id="signed-with-another-key"),
        pytest.param(make_token(exp=int(time.time()) - 60), id="expired"),
        pytest.param(make_token(iss="https://evil.example"), id="wrong-issuer"),
        pytest.param(make_token(aud="https://other-app.example"), id="wrong-audience"),
        pytest.param(make_token(sub=None), id="no-subject"),
        pytest.param(
            jwt.encode({"sub": "user-1"}, key="", algorithm="none"), id="unsigned-alg-none"
        ),
        pytest.param("not-a-jwt", id="garbage"),
    ],
)
def test_bad_tokens_are_rejected(client: TestClient, token: str) -> None:
    assert client.get("/me", headers=bearer(token)).status_code == 401


def test_unknown_role_gets_the_least_access(client: TestClient) -> None:
    response = client.get("/me", headers=bearer(make_token(role="superuser")))

    assert response.json()["role"] == "viewer"


def test_role_check_blocks_viewers_and_allows_admins(client: TestClient) -> None:
    viewer = client.get("/admin-only", headers=bearer(make_token(role="viewer")))
    admin = client.get("/admin-only", headers=bearer(make_token(role="admin")))

    assert viewer.status_code == 403
    assert admin.status_code == 200


def test_github_endpoints_require_login_but_health_does_not() -> None:
    with TestClient(app) as real_app:
        assert real_app.get("/github/overview").status_code == 401
        assert real_app.get("/health").status_code != 401
