"""Validates the JWT issued by the Spring backend. The copilot has no login of its own."""

from dataclasses import dataclass
from typing import Annotated, Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from staffy_copilot.config import Settings, get_settings

ROLES = {"ADMIN", "HR", "MANAGER", "EMPLOYEE"}
HMAC_ALGORITHMS = ["HS256", "HS384", "HS512"]

_bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    username: str
    role: str
    # The raw token, forwarded to Spring so Spring enforces this user's permissions.
    token: str


def decode_token(token: str, secret: str) -> dict[str, Any]:
    """Decode a Spring-issued token.

    Spring signs with the secret's raw UTF-8 bytes (see JwtService.java). jjwt picks the
    HMAC strength from the key length: HS256 for 32-47 bytes, HS384 for 48-63, HS512 for 64+.
    Only HMAC algorithms are accepted. Raises jwt.InvalidTokenError on any problem.
    """
    return jwt.decode(
        token,
        secret.encode("utf-8"),
        algorithms=HMAC_ALGORITHMS,
        options={"require": ["sub", "exp"]},
    )


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CurrentUser:
    if credentials is None:
        raise _unauthorized("Missing bearer token")
    try:
        claims = decode_token(credentials.credentials, settings.jwt_secret)
    except jwt.ExpiredSignatureError:
        raise _unauthorized("Token expired") from None
    except jwt.InvalidTokenError:
        raise _unauthorized("Invalid token") from None

    role = claims.get("role")
    if role not in ROLES:
        raise _unauthorized("Invalid token")
    return CurrentUser(username=claims["sub"], role=role, token=credentials.credentials)


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]


def require_roles(*roles: str):
    """Dependency factory for copilot-owned endpoints (e.g. the audit log)."""

    async def checker(user: CurrentUserDep) -> CurrentUser:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
        return user

    return checker
