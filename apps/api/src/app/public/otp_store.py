from __future__ import annotations

import hashlib
import re
import secrets
from dataclasses import dataclass
from uuid import UUID

import redis

from app.core.config import get_settings


_PHONE_DIGITS = re.compile(r"\D+")


def normalize_phone_e164(raw: str, *, default_region: str = "IN") -> str:
    """Normalize to E.164. Default region IN → +91 for 10-digit local numbers."""
    digits = _PHONE_DIGITS.sub("", (raw or "").strip())
    if not digits:
        raise ValueError("Phone number is required")
    if raw.strip().startswith("+") and len(digits) >= 10:
        return f"+{digits}"
    if default_region.upper() == "IN":
        if len(digits) == 10:
            return f"+91{digits}"
        if len(digits) == 12 and digits.startswith("91"):
            return f"+{digits}"
    if len(digits) >= 10:
        return f"+{digits}"
    raise ValueError("Enter a valid phone number with country code")


@dataclass(frozen=True)
class GuestSession:
    gallery_id: UUID
    phone_e164: str
    guest_id: UUID


class GuestOtpStore:
    """OTP codes + opaque guest sessions in Redis (SHA-256 hashed)."""

    def __init__(self, redis_url: str | None = None) -> None:
        settings = get_settings()
        self._client = redis.Redis.from_url(
            redis_url or settings.REDIS_URL,
            decode_responses=True,
        )
        self._otp_ttl = settings.GUEST_OTP_TTL_SECONDS
        self._session_ttl = settings.GUEST_SESSION_TTL_SECONDS

    @staticmethod
    def _hash(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def _otp_key(self, gallery_id: UUID, phone_e164: str) -> str:
        return f"guest_otp:{gallery_id}:{self._hash(phone_e164)}"

    def _session_key(self, token_hash: str) -> str:
        return f"guest_session:{token_hash}"

    def issue_otp(
        self,
        *,
        gallery_id: UUID,
        phone_e164: str,
        notify_opt_in: bool = True,
    ) -> str:
        code = f"{secrets.randbelow(1_000_000):06d}"
        flag = "1" if notify_opt_in else "0"
        payload = f"{self._hash(code)}|{phone_e164}|{flag}"
        self._client.set(self._otp_key(gallery_id, phone_e164), payload, ex=self._otp_ttl)
        return code

    def verify_otp(
        self,
        *,
        gallery_id: UUID,
        phone_e164: str,
        code: str,
    ) -> bool | None:
        """Return notify_opt_in if code matches, else None."""
        raw = self._client.get(self._otp_key(gallery_id, phone_e164))
        if not raw:
            return None
        parts = str(raw).split("|")
        if len(parts) != 3:
            return None
        stored_hash, stored_phone, flag = parts
        if stored_phone != phone_e164:
            return None
        if not secrets.compare_digest(stored_hash, self._hash(code.strip())):
            return None
        self._client.delete(self._otp_key(gallery_id, phone_e164))
        return flag == "1"

    def issue_session(
        self,
        *,
        gallery_id: UUID,
        phone_e164: str,
        guest_id: UUID,
    ) -> str:
        token = secrets.token_urlsafe(32)
        value = f"{gallery_id}|{phone_e164}|{guest_id}"
        self._client.set(
            self._session_key(self._hash(token)),
            value,
            ex=self._session_ttl,
        )
        return token

    def resolve_session(self, token: str | None) -> GuestSession | None:
        if not token:
            return None
        value = self._client.get(self._session_key(self._hash(token)))
        if not value:
            return None
        gallery_id, phone_e164, guest_id = str(value).split("|", 2)
        return GuestSession(
            gallery_id=UUID(gallery_id),
            phone_e164=phone_e164,
            guest_id=UUID(guest_id),
        )

    def revoke_session(self, token: str) -> None:
        self._client.delete(self._session_key(self._hash(token)))
