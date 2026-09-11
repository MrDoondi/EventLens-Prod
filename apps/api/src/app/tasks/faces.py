from __future__ import annotations

import logging
from uuid import UUID

from app.celery_app import celery_app
from app.face.indexing import index_photo_faces

logger = logging.getLogger("eventlens.tasks.faces")


@celery_app.task(
    name="app.tasks.faces.index_faces",
    bind=True,
    max_retries=3,
    default_retry_delay=15,
    acks_late=True,
)
def index_faces(self, photo_id: str) -> dict[str, int | str]:
    logger.info("index_faces start photo_id=%s", photo_id)
    try:
        count = index_photo_faces(UUID(photo_id))
        return {"photo_id": photo_id, "face_count": count}
    except Exception as exc:
        logger.exception("index_faces error photo_id=%s", photo_id)
        raise self.retry(exc=exc) from exc
