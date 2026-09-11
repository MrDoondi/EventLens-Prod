from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.photo.models import Photo


class PhotoRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def list_for_gallery(self, gallery_id: UUID) -> list[Photo]:
        return list(
            self._db.scalars(
                select(Photo)
                .where(Photo.gallery_id == gallery_id)
                .order_by(Photo.created_at.desc())
            )
        )

    def list_by_ids_for_gallery(
        self,
        gallery_id: UUID,
        photo_ids: list[UUID],
    ) -> list[Photo]:
        if not photo_ids:
            return []
        return list(
            self._db.scalars(
                select(Photo).where(
                    Photo.gallery_id == gallery_id,
                    Photo.id.in_(photo_ids),
                )
            )
        )

    def get(self, photo_id: UUID) -> Photo | None:
        return self._db.get(Photo, photo_id)

    def add(self, photo: Photo) -> Photo:
        self._db.add(photo)
        self._db.flush()
        return photo

    def delete(self, photo: Photo) -> None:
        self._db.delete(photo)
        self._db.flush()
