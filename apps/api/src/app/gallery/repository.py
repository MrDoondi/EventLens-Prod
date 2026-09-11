from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.gallery.models import Gallery


class GalleryRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_for_event(self, event_id: UUID) -> list[Gallery]:
        return list(
            self._db.scalars(
                select(Gallery)
                .where(Gallery.event_id == event_id)
                .order_by(Gallery.sort_order.asc(), Gallery.created_at.asc())
            )
        )

    def get(self, gallery_id: UUID) -> Gallery | None:
        return self._db.get(Gallery, gallery_id)

    def get_by_event_slug(self, event_id: UUID, slug: str) -> Gallery | None:
        return self._db.scalar(
            select(Gallery).where(Gallery.event_id == event_id, Gallery.slug == slug)
        )

    def add(self, gallery: Gallery) -> Gallery:
        self._db.add(gallery)
        self._db.flush()
        return gallery

    def delete(self, gallery: Gallery) -> None:
        self._db.delete(gallery)
        self._db.flush()
