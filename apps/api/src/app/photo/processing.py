from __future__ import annotations

import logging
from uuid import UUID

from app.core.audit import audit_log
from app.core.enums import PhotoStatus
from app.db import models as _models  # noqa: F401
from app.db.session import get_session_factory
from app.events.models import Event
from app.face.queue import enqueue_index_faces
from app.gallery.models import Gallery
from app.organization.models import Organization
from app.photo.models import Photo
from app.photo.watermark import apply_watermark, make_web_image
from app.providers.factory import get_storage
from app.validators.image import make_thumbnail

logger = logging.getLogger("eventlens.photo.processing")


def thumbnail_key_for(storage_key: str) -> str:
    if "/originals/" in storage_key:
        base = storage_key.replace("/originals/", "/thumbnails/", 1)
    else:
        base = f"{storage_key}.thumb"
    if "." in base.rsplit("/", 1)[-1]:
        base = base.rsplit(".", 1)[0] + ".jpg"
    else:
        base = f"{base}.jpg"
    return base


def web_key_for(storage_key: str) -> str:
    if "/originals/" in storage_key:
        base = storage_key.replace("/originals/", "/web/", 1)
    else:
        base = f"{storage_key}.web"
    if "." in base.rsplit("/", 1)[-1]:
        base = base.rsplit(".", 1)[0] + ".jpg"
    else:
        base = f"{base}.jpg"
    return base


def process_photo(photo_id: UUID, *, index_faces: bool = True) -> Photo:
    db = get_session_factory()()
    storage = get_storage()
    photo: Photo | None = None
    try:
        photo = db.get(Photo, photo_id)
        if photo is None:
            raise ValueError(f"Photo {photo_id} not found")

        photo.status = PhotoStatus.PROCESSING
        db.commit()

        gallery = db.get(Gallery, photo.gallery_id)
        event = db.get(Event, gallery.event_id) if gallery else None
        org = db.get(Organization, event.organization_id) if event else None

        original = storage.get_bytes(photo.storage_key)
        thumb_bytes, width, height = make_thumbnail(original)
        web_bytes, _, _ = make_web_image(original)

        watermark_on = bool(gallery and gallery.watermark_enabled)
        if watermark_on:
            logo_bytes = None
            if org and org.logo_url:
                try:
                    logo_bytes = storage.get_bytes(org.logo_url)
                except Exception:
                    logger.exception("Failed to load org logo for watermark org_id=%s", org.id)
            web_bytes = apply_watermark(
                web_bytes,
                logo_bytes=logo_bytes,
                text=(org.name if org else None) or "EventLens",
            )

        thumb_key = thumbnail_key_for(photo.storage_key)
        web_key = web_key_for(photo.storage_key)
        storage.put_bytes(key=thumb_key, data=thumb_bytes, content_type="image/jpeg")
        storage.put_bytes(key=web_key, data=web_bytes, content_type="image/jpeg")

        photo.width = width
        photo.height = height
        photo.thumbnail_key = thumb_key
        photo.web_key = web_key
        photo.status = PhotoStatus.READY
        db.commit()
        db.refresh(photo)

        audit_log(
            "photo.processed",
            actor_id=photo.uploaded_by,
            resource_type="photo",
            resource_id=photo.id,
            metadata={
                "status": photo.status.value,
                "thumbnail_key": thumb_key,
                "web_key": web_key,
                "watermarked": watermark_on,
            },
        )
        if index_faces:
            enqueue_index_faces(photo.id)
        return photo
    except Exception:
        logger.exception("process_photo failed photo_id=%s", photo_id)
        if photo is not None:
            photo.status = PhotoStatus.FAILED
            db.commit()
            audit_log(
                "photo.process_failed",
                actor_id=photo.uploaded_by,
                resource_type="photo",
                resource_id=photo.id,
            )
        raise
    finally:
        db.close()
