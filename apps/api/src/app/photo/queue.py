from __future__ import annotations

from uuid import UUID

from app.celery_app import celery_app


def enqueue_process_photo(photo_id: UUID, *, index_faces: bool = True) -> None:
    celery_app.send_task(
        "app.tasks.photos.process_photo",
        args=[str(photo_id)],
        kwargs={"index_faces": index_faces},
        queue="photo",
    )
