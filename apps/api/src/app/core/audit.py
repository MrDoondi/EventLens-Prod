from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

logger = logging.getLogger("eventlens.audit")


def audit_log(
    action: str,
    *,
    actor_id: UUID | None = None,
    organization_id: UUID | None = None,
    resource_type: str | None = None,
    resource_id: UUID | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    logger.info(
        "audit action=%s actor=%s org=%s resource=%s:%s meta=%s",
        action,
        actor_id,
        organization_id,
        resource_type,
        resource_id,
        metadata or {},
    )
