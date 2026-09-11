from __future__ import annotations

import logging

from celery import Celery
from celery.signals import worker_process_init

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db import models as _models  # noqa: F401 — register ORM mappers for workers

settings = get_settings()
configure_logging(json_logs=settings.LOG_JSON)

logger = logging.getLogger("eventlens.celery")

celery_app = Celery(
    "eventlens",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks.photos", "app.tasks.faces"],
)

celery_app.conf.update(
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_track_started=True,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_routes={
        "app.tasks.photos.process_photo": {"queue": "photo"},
        "app.tasks.photos.import_google_drive_folder": {"queue": "photo"},
        "app.tasks.faces.index_faces": {"queue": "face"},
    },
    task_default_queue="photo",
)


@worker_process_init.connect
def _warm_face_on_worker_start(**_kwargs: object) -> None:
    from app.face.warmup import warm_face_embedder

    if get_settings().FACE_WARMUP_ON_STARTUP:
        logger.info("worker process init: warming face engine")
        warm_face_embedder()
