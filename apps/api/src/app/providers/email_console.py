from __future__ import annotations

import logging

from app.ports.email import EmailBackend

logger = logging.getLogger("eventlens.email")


class ConsoleEmailBackend(EmailBackend):
    def send(self, *, to: str, subject: str, body: str) -> None:
        logger.info("email to=%s subject=%s body=%s", to, subject, body[:200])
