from __future__ import annotations

import hashlib
import secrets
from uuid import UUID

import redis

from app.core.config import get_settings


class RefreshTokenStore:
    """Opaque refresh tokens stored as SHA-256 hashes in Redis."""

    def __init__(self, redis_url: str | None = None) -> None:
        settings = get_settings()
        self._client = redis.Redis.from_url(
            redis_url or settings.REDIS_URL,
            decode_responses=True,
        )
        self._ttl_seconds = settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60

    @staticmethod
    def _hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def _key(self, token_hash: str) -> str:
        return f"refresh:{token_hash}"

    def issue(self, *, account_id: UUID) -> str:
        raw = secrets.token_urlsafe(48)
        token_hash = self._hash(raw)
        self._client.set(
            self._key(token_hash),
            str(account_id),
            ex=self._ttl_seconds,
        )
        return raw

    def resolve(self, raw_token: str) -> UUID | None:
        token_hash = self._hash(raw_token)
        value = self._client.get(self._key(token_hash))
        if not value:
            return None
        return UUID(str(value))

    def revoke(self, raw_token: str) -> None:
        self._client.delete(self._key(self._hash(raw_token)))

    def rotate(self, *, old_token: str, account_id: UUID) -> str:
        self.revoke(old_token)
        return self.issue(account_id=account_id)
