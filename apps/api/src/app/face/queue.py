from __future__ import annotations

from uuid import UUID

from app.celery_app import celery_app


def enqueue_index_faces(photo_id: UUID) -> None:
    celery_app.send_task(
        "app.tasks.faces.index_faces",
        args=[str(photo_id)],
        queue="face",
    )
