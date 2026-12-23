"""Request authentication.

The dashboard (Next.js + Better Auth) logs users in and signs a short-lived JWT for each API
call. We verify it with the dashboard's *public* keys (JWKS), so the two services never share
a secret, and a stolen token stops working after 15 minutes.
"""

from collections.abc import Callable
from functools import lru_cache
from typing import Annotated, Literal, get_args

import jwt
import structlog
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from baltictech.core.config import get_settings

log = structlog.get_logger()

Role = Literal["viewer", "analyst", "admin"]
ROLES: tuple[str, ...] = get_args(Role)


class CurrentUser(BaseModel):
    id: str
    email: str | None = None
    role: Role = "viewer"


@lru_cache
def get_jwks_client() -> jwt.PyJWKClient:
    # Keys are cached for an hour, so normal requests never call the dashboard.
    return jwt.PyJWKClient(get_settings().auth_jwks_url, lifespan=3600, timeout=5)


_bearer = HTTPBearer(auto_error=False)

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Not authenticated",
    headers={"WWW-Authenticate": "Bearer"},
)


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    jwks: Annotated[jwt.PyJWKClient, Depends(get_jwks_client)],
) -> CurrentUser:
    if credentials is None:
        raise _UNAUTHORIZED
    settings = get_settings()
    token = credentials.credentials
    try:
        signing_key = jwks.get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token,
            signing_key.key,
            algorithms=["EdDSA"],
            issuer=settings.auth_issuer,
            audience=settings.auth_audience,
            options={"require": ["exp", "iat", "sub", "iss", "aud"]},
        )
    except jwt.PyJWTError as exc:  # also covers JWKS fetch failures
        log.info("auth_rejected", reason=type(exc).__name__)
        raise _UNAUTHORIZED from exc

    role = claims.get("role")
    return CurrentUser(
        id=claims["sub"],
        email=claims.get("email"),
        role=role if role in ROLES else "viewer",  # unknown roles get the least access
    )


def require_role(*allowed: Role) -> Callable[[CurrentUser], CurrentUser]:
    """Dependency factory: `Depends(require_role("admin"))`."""

    def check(user: Annotated[CurrentUser, Depends(current_user)]) -> CurrentUser:
        if user.role not in allowed:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Insufficient role")
        return user

    return check
