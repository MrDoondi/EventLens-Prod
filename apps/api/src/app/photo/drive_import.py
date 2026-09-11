from __future__ import annotations

import logging
from uuid import UUID

from app.celery_app import celery_app

logger = logging.getLogger("eventlens.drive")


def enqueue_google_drive_import(
    *,
    gallery_id: UUID,
    organization_id: UUID,
    account_id: UUID,
    folder_id: str,
    folder_name: str | None = None,
) -> None:
    celery_app.send_task(
        "app.tasks.photos.import_google_drive_folder",
        args=[
            str(gallery_id),
            str(organization_id),
            str(account_id),
            folder_id,
            folder_name,
        ],
        queue="photo",
    )


def import_google_drive_folder(
    *,
    gallery_id: UUID,
    organization_id: UUID,
    account_id: UUID,
    folder_id: str,
    folder_name: str | None = None,
) -> dict[str, int | str]:
    from app.core.audit import audit_log
    from app.core.config import get_settings
    from app.db.session import get_session_factory
    from app.integrations.google_drive import (
        download_drive_file,
        list_drive_images,
        refresh_access_token,
    )
    from app.integrations.service import GoogleIntegrationService
    from app.photo.service import PhotoService

    settings = get_settings()
    db = get_session_factory()()
    imported = 0
    skipped = 0
    try:
        refresh = GoogleIntegrationService(db).refresh_token_plain(organization_id)
        access = refresh_access_token(refresh).access_token
        files = list_drive_images(
            access,
            folder_id,
            max_files=settings.GOOGLE_DRIVE_IMPORT_MAX_FILES,
        )
        service = PhotoService(db)
        for item in files:
            try:
                data = download_drive_file(access, item.id)
                service.ingest_bytes(
                    organization_id=organization_id,
                    account_id=account_id,
                    gallery_id=gallery_id,
                    data=data,
                    filename=item.name,
                    content_type=item.mime_type,
                    source="google_drive",
                )
                imported += 1
            except Exception:
                logger.exception(
                    "drive import skip file_id=%s gallery_id=%s",
                    item.id,
                    gallery_id,
                )
                skipped += 1
                db.rollback()
        audit_log(
            "gallery.google_drive_imported",
            actor_id=account_id,
            organization_id=organization_id,
            resource_type="gallery",
            resource_id=gallery_id,
            metadata={
                "folder_id": folder_id,
                "folder_name": folder_name,
                "imported": imported,
                "skipped": skipped,
                "listed": len(files),
            },
        )
        return {
            "gallery_id": str(gallery_id),
            "imported": imported,
            "skipped": skipped,
            "listed": len(files),
        }
    finally:
        db.close()
