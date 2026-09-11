from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.enums import SubscriptionPlan
from app.core.quotas import QuotaExceededError, OrgQuotas, quotas_for
from app.events.models import Event
from app.gallery.models import Gallery
from app.organization.models import Organization
from app.photo.models import Photo


def org_usage(db: Session, organization_id: UUID) -> tuple[int, int]:
    row = db.execute(
        select(func.count(Photo.id), func.coalesce(func.sum(Photo.file_size), 0))
        .select_from(Photo)
        .join(Gallery, Gallery.id == Photo.gallery_id)
        .join(Event, Event.id == Gallery.event_id)
        .where(Event.organization_id == organization_id)
    ).one()
    return int(row[0]), int(row[1])


def assert_can_upload(
    db: Session,
    organization: Organization,
    *,
    additional_bytes: int,
) -> OrgQuotas:
    quotas = quotas_for(organization.subscription_plan)
    photo_count, storage_bytes = org_usage(db, organization.id)
    if photo_count + 1 > quotas.max_photos:
        raise QuotaExceededError(
            f"Photo limit reached ({quotas.max_photos} for plan {organization.subscription_plan.value})"
        )
    if storage_bytes + additional_bytes > quotas.max_storage_bytes:
        raise QuotaExceededError(
            f"Storage limit reached for plan {organization.subscription_plan.value}"
        )
    return quotas


def quotas_for_plan(plan: SubscriptionPlan) -> OrgQuotas:
    return quotas_for(plan)
