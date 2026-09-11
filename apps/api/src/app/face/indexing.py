from __future__ import annotations

import logging
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.audit import audit_log
from app.core.enums import PhotoStatus
from app.db import models as _models  # noqa: F401
from app.db.session import get_session_factory
from app.events.models import Event
from app.face.quality import filter_quality_faces
from app.gallery.models import Gallery
from app.photo.models import Photo
from app.ports.face_embedder import FaceEmbedder
from app.ports.storage import StorageBackend
from app.ports.vector_store import FacePoint, VectorStore
from app.providers.factory import get_face_embedder, get_storage, get_vector_store

logger = logging.getLogger("eventlens.face.indexing")


def index_photo_faces(
    photo_id: UUID,
    *,
    db: Session | None = None,
    embedder: FaceEmbedder | None = None,
    vector_store: VectorStore | None = None,
    storage: StorageBackend | None = None,
) -> int:
    owns_session = db is None
    session = db or get_session_factory()()
    active_embedder = embedder or get_face_embedder()
    active_store = vector_store or get_vector_store()
    active_storage = storage or get_storage()

    try:
        photo = session.get(Photo, photo_id)
        if photo is None or photo.status != PhotoStatus.READY:
            return 0

        gallery = session.get(Gallery, photo.gallery_id)
        if gallery is None:
            return 0
        event = session.get(Event, gallery.event_id)
        if event is None:
            return 0

        original = active_storage.get_bytes(photo.storage_key)
        suffix = Path(photo.filename).suffix or ".jpg"
        with tempfile.NamedTemporaryFile(suffix=suffix) as temp:
            temp.write(original)
            temp.flush()
            faces = filter_quality_faces(active_embedder.detect_and_embed(Path(temp.name)))

        points = [
            FacePoint(
                photo_id=photo.id,
                gallery_id=photo.gallery_id,
                org_id=event.organization_id,
                embedding=face.embedding,
                face_index=index,
                det_score=face.det_score,
                bbox=face.bbox,
            )
            for index, face in enumerate(faces)
        ]
        count = active_store.replace_photo_faces(photo.id, points)

        photo.face_count = count
        photo.faces_indexed_at = datetime.now(timezone.utc)
        session.commit()

        audit_log(
            "photo.faces_indexed",
            actor_id=photo.uploaded_by,
            organization_id=event.organization_id,
            resource_type="photo",
            resource_id=photo.id,
            metadata={"gallery_id": str(photo.gallery_id), "face_count": count},
        )
        logger.info("indexed photo_id=%s faces=%s", photo_id, count)
        return count
    except Exception:
        session.rollback()
        raise
    finally:
        if owns_session:
            session.close()
