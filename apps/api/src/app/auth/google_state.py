"""Redis stores for Google studio OAuth state and pending signup."""

from __future__ import annotations

import secrets

import redis

from app.core.config import get_settings


class GoogleAuthStateStore:
    """Short-lived OAuth state → return_to (unauthenticated start)."""

    def __init__(self, redis_url: str | None = None) -> None:
        settings = get_settings()
        self._client = redis.Redis.from_url(
            redis_url or settings.REDIS_URL,
            decode_responses=True,
        )
        self._ttl = 600

    def issue(self, *, return_to: str) -> str:
        state = secrets.token_urlsafe(24)
        self._client.setex(f"google_auth_state:{state}", self._ttl, return_to)
        return state

    def consume(self, state: str) -> str | None:
        key = f"google_auth_state:{state}"
        value = self._client.get(key)
        if not value:
            return None
        self._client.delete(key)
        return str(value)


class GoogleAuthPendingStore:
    """Pending Google signup awaiting studio name."""

    def __init__(self, redis_url: str | None = None) -> None:
        settings = get_settings()
        self._client = redis.Redis.from_url(
            redis_url or settings.REDIS_URL,
            decode_responses=True,
        )
        self._ttl = 600

    def issue(self, *, google_sub: str, email: str, full_name: str) -> str:
        token = secrets.token_urlsafe(32)
        value = f"{google_sub}|{email}|{full_name}"
        self._client.setex(f"google_auth_pending:{token}", self._ttl, value)
        return token

    def consume(self, token: str) -> tuple[str, str, str] | None:
        key = f"google_auth_pending:{token}"
        value = self._client.get(key)
        if not value:
            return None
        self._client.delete(key)
        parts = str(value).split("|", 2)
        if len(parts) != 3:
            return None
        return parts[0], parts[1], parts[2]
