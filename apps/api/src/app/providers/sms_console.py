from __future__ import annotations

import logging

from app.ports.sms import SmsBackend

logger = logging.getLogger("eventlens.sms")


class ConsoleSmsBackend(SmsBackend):
    """Dev/local SMS: log delivery. Code is logged only outside production."""

    def send_otp(self, *, phone_e164: str, code: str) -> None:
        from app.core.config import get_settings

        if get_settings().is_production:
            logger.info("sms_otp queued to=%s (code redacted)", phone_e164)
            return
        # Local/demo only — never returned in API responses.
        logger.info("sms_otp_dev to=%s code=%s", phone_e164, code)


class MemorySmsBackend(SmsBackend):
    """Test double that records the last OTP without logging secrets to handlers."""

    last_phone: str | None = None
    last_code: str | None = None

    def send_otp(self, *, phone_e164: str, code: str) -> None:
        MemorySmsBackend.last_phone = phone_e164
        MemorySmsBackend.last_code = code
