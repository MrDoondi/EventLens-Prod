from __future__ import annotations

import secrets
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.account.models import Account
from app.admin.schemas import (
    AdminAccountItem,
    AdminOrganizationDetail,
    AdminOrganizationListItem,
    AdminOrganizationPatch,
)
from app.auth.jwt import create_admin_token
from app.core.audit import audit_log
from app.core.config import get_settings
from app.core.enums import AccountRole
from app.core.exceptions import EventLensError, NotFoundError, UnauthorizedError
from app.core.quota_service import org_usage
from app.core.quotas import quotas_for
from app.events.models import Event
from app.gallery.models import Gallery
from app.organization.models import Organization
from app.photo.cleanup import purge_photo_assets
from app.photo.models import Photo
from app.providers.factory import get_storage


class AdminService:
    def __init__(self, db: Session) -> None:
        self._db = db

    def login(self, *, username: str, password: str) -> str:
        settings = get_settings()
        if not settings.admin_configured:
            raise NotFoundError()
        user_ok = secrets.compare_digest(username, settings.ADMIN_USERNAME)
        pass_ok = secrets.compare_digest(password, settings.ADMIN_PASSWORD)
        if not (user_ok and pass_ok):
            raise UnauthorizedError("Invalid username or password")
        return create_admin_token()

    def list_organizations(self, *, query: str | None = None) -> list[Organization]:
        stmt = select(Organization).options(selectinload(Organization.accounts)).order_by(
            Organization.created_at.desc()
        )
        q = (query or "").strip()
        if q:
            pattern = f"%{q}%"
            stmt = stmt.outerjoin(Account, Account.organization_id == Organization.id).where(
                or_(
                    Organization.name.ilike(pattern),
                    Organization.slug.ilike(pattern),
                    Account.email.ilike(pattern),
                )
            ).distinct()
        return list(self._db.scalars(stmt).unique().all())

    def get_organization(self, org_id: UUID) -> Organization:
        org = self._db.scalar(
            select(Organization)
            .options(selectinload(Organization.accounts))
            .where(Organization.id == org_id)
        )
        if org is None:
            raise NotFoundError("Studio not found")
        return org

    def event_gallery_counts(self, org_id: UUID) -> tuple[int, int]:
        event_count = int(
            self._db.scalar(
                select(func.count(Event.id)).where(Event.organization_id == org_id)
            )
            or 0
        )
        gallery_count = int(
            self._db.scalar(
                select(func.count(Gallery.id))
                .select_from(Gallery)
                .join(Event, Event.id == Gallery.event_id)
                .where(Event.organization_id == org_id)
            )
            or 0
        )
        return event_count, gallery_count

    def patch_organization(self, org_id: UUID, data: AdminOrganizationPatch) -> Organization:
        org = self.get_organization(org_id)
        old_plan = org.subscription_plan.value
        old_active = org.is_active
        if data.subscription_plan is not None:
            org.subscription_plan = data.subscription_plan
        if data.is_active is not None:
            org.is_active = data.is_active
        self._db.commit()
        self._db.refresh(org)
        audit_log(
            "admin.organization.updated",
            organization_id=org.id,
            resource_type="organization",
            resource_id=org.id,
            metadata={
                "old_plan": old_plan,
                "new_plan": org.subscription_plan.value,
                "old_active": old_active,
                "new_active": org.is_active,
            },
        )
        return org

    def delete_organization(self, org_id: UUID, *, confirm_name: str) -> None:
        org = self.get_organization(org_id)
        if confirm_name.strip() != org.name:
            raise EventLensError(
                "Studio name does not match. Type the exact name to delete.",
                code="confirm_mismatch",
                status_code=400,
            )

        photos = list(
            self._db.scalars(
                select(Photo)
                .join(Gallery, Gallery.id == Photo.gallery_id)
                .join(Event, Event.id == Gallery.event_id)
                .where(Event.organization_id == org.id)
            ).all()
        )
        purge_photo_assets(photos)

        storage = get_storage()
        if org.logo_url:
            try:
                storage.delete(org.logo_url)
            except Exception:
                pass

        org_name = org.name
        self._db.delete(org)
        self._db.commit()
        audit_log(
            "admin.organization.deleted",
            organization_id=org_id,
            resource_type="organization",
            resource_id=org_id,
            metadata={"name": org_name, "photos_purged": len(photos)},
        )

    def usage_payload(self, org: Organization) -> dict:
        photos_used, storage_used = org_usage(self._db, org.id)
        quotas = quotas_for(org.subscription_plan)
        owner_email = None
        for account in org.accounts:
            if account.role == AccountRole.OWNER:
                owner_email = account.email
                break
        if owner_email is None and org.accounts:
            owner_email = org.accounts[0].email
        return {
            "photos_used": photos_used,
            "storage_bytes_used": storage_used,
            "photos_limit": quotas.max_photos,
            "storage_bytes_limit": quotas.max_storage_bytes,
            "owner_email": owner_email,
        }

    def to_list_item(self, org: Organization) -> AdminOrganizationListItem:
        usage = self.usage_payload(org)
        return AdminOrganizationListItem(
            id=org.id,
            name=org.name,
            slug=org.slug,
            subscription_plan=org.subscription_plan,
            is_active=org.is_active,
            created_at=org.created_at,
            **usage,
        )

    def to_detail(self, org: Organization) -> AdminOrganizationDetail:
        events, galleries = self.event_gallery_counts(org.id)
        usage = self.usage_payload(org)
        return AdminOrganizationDetail(
            id=org.id,
            name=org.name,
            slug=org.slug,
            subscription_plan=org.subscription_plan,
            is_active=org.is_active,
            created_at=org.created_at,
            google_connected=bool(org.google_refresh_token_enc),
            google_account_email=org.google_account_email,
            event_count=events,
            gallery_count=galleries,
            accounts=[
                AdminAccountItem(
                    id=account.id,
                    full_name=account.full_name,
                    email=account.email,
                    role=account.role,
                    is_active=account.is_active,
                )
                for account in org.accounts
            ],
            **usage,
        )
