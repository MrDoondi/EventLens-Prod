from __future__ import annotations

import logging
from collections.abc import Iterable

from app.photo.models import Photo
from app.ports.storage import StorageBackend
from app.ports.vector_store import VectorStore
from app.providers.factory import get_storage, get_vector_store

logger = logging.getLogger("eventlens.photo.cleanup")


def purge_photo_assets(
    photos: Iterable[Photo],
    *,
    storage: StorageBackend | None = None,
    vectors: VectorStore | None = None,
) -> None:
    """Remove MinIO keys and Qdrant vectors for photos before DB cascade delete."""
    store = storage or get_storage()
    vector_store = vectors or get_vector_store()
    for photo in photos:
        keys = [photo.storage_key]
        if photo.thumbnail_key:
            keys.append(photo.thumbnail_key)
        if photo.web_key:
            keys.append(photo.web_key)
        for key in keys:
            if not key:
                continue
            try:
                store.delete(key)
            except Exception:
                logger.exception("Failed to delete storage key=%s", key)
        try:
            vector_store.delete_by_photo(photo.id)
        except Exception:
            logger.exception("Failed to delete face vectors for photo_id=%s", photo.id)
