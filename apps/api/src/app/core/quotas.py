from __future__ import annotations

from dataclasses import dataclass

from app.core.enums import SubscriptionPlan
from app.core.exceptions import EventLensError


@dataclass(frozen=True)
class OrgQuotas:
    max_photos: int
    max_storage_bytes: int


QUOTAS_BY_PLAN: dict[SubscriptionPlan, OrgQuotas] = {
    SubscriptionPlan.FREE: OrgQuotas(max_photos=500, max_storage_bytes=2 * 1024**3),
    SubscriptionPlan.STARTER: OrgQuotas(max_photos=5_000, max_storage_bytes=20 * 1024**3),
    SubscriptionPlan.PROFESSIONAL: OrgQuotas(max_photos=50_000, max_storage_bytes=200 * 1024**3),
    SubscriptionPlan.ENTERPRISE: OrgQuotas(max_photos=500_000, max_storage_bytes=2 * 1024**4),
}


class QuotaExceededError(EventLensError):
    def __init__(self, message: str = "Organization quota exceeded") -> None:
        super().__init__(message, code="quota_exceeded", status_code=402)


def quotas_for(plan: SubscriptionPlan) -> OrgQuotas:
    return QUOTAS_BY_PLAN.get(plan, QUOTAS_BY_PLAN[SubscriptionPlan.STARTER])
