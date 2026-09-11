from __future__ import annotations

from abc import ABC, abstractmethod


class SmsBackend(ABC):
    """Send one-time codes to a phone number. Never return the code to callers."""

    @abstractmethod
    def send_otp(self, *, phone_e164: str, code: str) -> None:
        raise NotImplementedError
