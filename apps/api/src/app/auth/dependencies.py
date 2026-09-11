from __future__ import annotations

from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.account.models import Account
from app.auth.jwt import decode_access_token, decode_admin_token
from app.auth.refresh_store import RefreshTokenStore
from app.auth.service import AuthService
from app.core.config import get_settings
from app.core.enums import AccountRole
from app.core.exceptions import ForbiddenError, NotFoundError, RateLimitError, UnauthorizedError
from app.db.session import get_db
from app.providers.factory import get_rate_limiter

bearer_scheme = HTTPBearer(auto_error=False)


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(db=db, refresh_store=RefreshTokenStore())


def get_current_account(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
    service: AuthService = Depends(get_auth_service),
) -> Account:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing bearer token")
    return service.get_account_from_access_token(credentials.credentials)


def require_roles(*roles: AccountRole) -> Callable[..., Account]:
    allowed = set(roles)

    def dependency(
        account: Account = Depends(get_current_account),
    ) -> Account:
        if account.role not in allowed:
            raise ForbiddenError("Insufficient permissions")
        return account

    return dependency


def rate_limit(*, scope: str, limit: int, window_seconds: int = 60):
    def dependency(request: Request) -> None:
        if get_settings().APP_ENV.lower() in {"test", "testing"}:
            return
        client_host = request.client.host if request.client else "unknown"
        key = f"{scope}:{client_host}"
        allowed = get_rate_limiter().hit(
            key,
            limit=limit,
            window_seconds=window_seconds,
        )
        if not allowed:
            raise RateLimitError(f"Too many requests for {scope}")

    return dependency


def require_platform_admin(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> str:
    """Single env-configured operator. Missing/invalid token → 401. Studio JWT → 404."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing bearer token")
    token = credentials.credentials
    try:
        decode_admin_token(token)
    except UnauthorizedError:
        try:
            decode_access_token(token)
        except UnauthorizedError:
            raise UnauthorizedError("Invalid or expired admin token") from None
        raise NotFoundError() from None
    return "platform_admin"
