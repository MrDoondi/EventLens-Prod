from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.account.models import Account
from app.auth.repository import OrganizationRepository
from app.core.audit import audit_log
from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.core.quota_service import org_usage
from app.core.quotas import quotas_for
from app.organization.models import Organization
from app.organization.schemas import OrganizationOut
from app.ports.storage import StorageBackend
from app.providers.factory import get_storage
from app.validators.image import validate_image_bytes


def logo_signed_url(
    organization: Organization,
    *,
    storage: StorageBackend | None = None,
    expires_in: int | None = None,
) -> str | None:
    key = organization.logo_url
    if not key:
        return None
    backend = storage or get_storage()
    settings = get_settings()
    return backend.generate_presigned_url(
        key,
        expires_in=expires_in or settings.SIGNED_URL_EXPIRES_SECONDS,
    )


def organization_to_out(
    organization: Organization,
    *,
    db: Session,
    storage: StorageBackend | None = None,
) -> OrganizationOut:
    quotas = quotas_for(organization.subscription_plan)
    photos_used, storage_bytes_used = org_usage(db, organization.id)
    return OrganizationOut(
        id=organization.id,
        name=organization.name,
        slug=organization.slug,
        subscription_plan=organization.subscription_plan,
        is_active=organization.is_active,
        logo_url=logo_signed_url(organization, storage=storage),
        photos_used=photos_used,
        photos_limit=quotas.max_photos,
        storage_bytes_used=storage_bytes_used,
        storage_bytes_limit=quotas.max_storage_bytes,
    )


class OrganizationService:
    def __init__(
        self,
        db: Session,
        *,
        storage: StorageBackend | None = None,
    ) -> None:
        self._db = db
        self._orgs = OrganizationRepository(db)
        self._storage = storage or get_storage()
        self._settings = get_settings()

    def get_mine(self, account: Account) -> OrganizationOut:
        org = self._require_org(account)
        return organization_to_out(org, db=self._db, storage=self._storage)

    async def upload_logo(self, account: Account, file: UploadFile) -> OrganizationOut:
        org = self._require_org(account)
        data = await file.read()
        content_type = validate_image_bytes(
            data,
            max_size=self._settings.MAX_LOGO_SIZE,
            filename=file.filename,
            content_type=file.content_type,
        )
        extension = Path(file.filename or "logo.png").suffix.lower() or ".png"
        if extension not in {".jpg", ".jpeg", ".png", ".webp"}:
            extension = ".png"
        key = f"organizations/{org.id}/branding/logo-{uuid4().hex}{extension}"
        previous = org.logo_url
        self._storage.put_bytes(key=key, data=data, content_type=content_type)
        org.logo_url = key
        self._db.commit()
        self._db.refresh(org)
        if previous and previous != key:
            try:
                self._storage.delete(previous)
            except Exception:
                pass
        audit_log(
            "organization.logo_uploaded",
            actor_id=account.id,
            organization_id=org.id,
            resource_type="organization",
            resource_id=org.id,
            metadata={"logo_key": key},
        )
        return organization_to_out(org, db=self._db, storage=self._storage)

    def remove_logo(self, account: Account) -> OrganizationOut:
        org = self._require_org(account)
        previous = org.logo_url
        org.logo_url = None
        self._db.commit()
        self._db.refresh(org)
        if previous:
            try:
                self._storage.delete(previous)
            except Exception:
                pass
        audit_log(
            "organization.logo_removed",
            actor_id=account.id,
            organization_id=org.id,
            resource_type="organization",
            resource_id=org.id,
        )
        return organization_to_out(org, db=self._db, storage=self._storage)

    def _require_org(self, account: Account) -> Organization:
        org = self._orgs.get_by_id(account.organization_id)
        if org is None:
            raise NotFoundError("Organization not found")
        return org
