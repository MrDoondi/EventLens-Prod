from __future__ import annotations

import logging
from uuid import UUID

from app.celery_app import celery_app
from app.photo.drive_import import import_google_drive_folder as run_drive_import
from app.photo.processing import process_photo as run_process_photo

logger = logging.getLogger("eventlens.tasks.photos")


@celery_app.task(
    name="app.tasks.photos.process_photo",
    bind=True,
    max_retries=3,
    default_retry_delay=10,
    acks_late=True,
)
def process_photo(self, photo_id: str, index_faces: bool = True) -> dict[str, str]:
    logger.info("process_photo start photo_id=%s index_faces=%s", photo_id, index_faces)
    try:
        photo = run_process_photo(UUID(photo_id), index_faces=index_faces)
        return {"photo_id": photo_id, "status": photo.status.value}
    except ValueError:
        logger.exception("process_photo permanent failure photo_id=%s", photo_id)
        raise
    except Exception as exc:
        logger.exception("process_photo error photo_id=%s", photo_id)
        raise self.retry(exc=exc) from exc


@celery_app.task(
    name="app.tasks.photos.import_google_drive_folder",
    bind=True,
    max_retries=1,
    default_retry_delay=30,
    acks_late=True,
)
def import_google_drive_folder(
    self,
    gallery_id: str,
    organization_id: str,
    account_id: str,
    folder_id: str,
    folder_name: str | None = None,
) -> dict[str, int | str]:
    logger.info(
        "import_google_drive_folder start gallery_id=%s folder_id=%s",
        gallery_id,
        folder_id,
    )
    try:
        return run_drive_import(
            gallery_id=UUID(gallery_id),
            organization_id=UUID(organization_id),
            account_id=UUID(account_id),
            folder_id=folder_id,
            folder_name=folder_name,
        )
    except Exception as exc:
        logger.exception(
            "import_google_drive_folder error gallery_id=%s folder_id=%s",
            gallery_id,
            folder_id,
        )
        raise self.retry(exc=exc) from exc
