from __future__ import annotations

import secrets
from uuid import UUID

import redis

from app.core.config import get_settings


class GoogleOAuthStateStore:
    """Short-lived OAuth state → account/org/return_to."""

    def __init__(self, redis_url: str | None = None) -> None:
        settings = get_settings()
        self._client = redis.Redis.from_url(
            redis_url or settings.REDIS_URL,
            decode_responses=True,
        )
        self._ttl = 600

    def issue(self, *, account_id: UUID, organization_id: UUID, return_to: str) -> str:
        state = secrets.token_urlsafe(24)
        value = f"{account_id}|{organization_id}|{return_to}"
        self._client.setex(f"google_oauth_state:{state}", self._ttl, value)
        return state

    def consume(self, state: str) -> tuple[UUID, UUID, str] | None:
        key = f"google_oauth_state:{state}"
        value = self._client.get(key)
        if not value:
            return None
        self._client.delete(key)
        account_id, organization_id, return_to = str(value).split("|", 2)
        return UUID(account_id), UUID(organization_id), return_to
