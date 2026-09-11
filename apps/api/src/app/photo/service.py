from __future__ import annotations

import logging
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.account.models import Account
from app.core.audit import audit_log
from app.core.config import get_settings
from app.core.enums import PhotoStatus
from app.core.exceptions import NotFoundError
from app.core.quota_service import assert_can_upload
from app.events.repository import EventRepository
from app.gallery.repository import GalleryRepository
from app.organization.models import Organization
from app.photo.models import Photo
from app.photo.cleanup import purge_photo_assets
from app.photo.queue import enqueue_process_photo
from app.photo.repository import PhotoRepository
from app.photo.schemas import PhotoOut
from app.ports.storage import StorageBackend
from app.providers.factory import get_storage
from app.validators.image import validate_image_bytes

logger = logging.getLogger("eventlens.photo")


class PhotoService:
    def __init__(
        self,
        db: Session,
        storage: StorageBackend | None = None,
    ) -> None:
        self._db = db
        self._repo = PhotoRepository(db)
        self._galleries = GalleryRepository(db)
        self._events = EventRepository(db)
        self._storage = storage or get_storage()
        self._settings = get_settings()

    def list_for_gallery(self, account: Account, gallery_id: UUID) -> list[PhotoOut]:
        self._require_gallery(account, gallery_id)
        return [self._to_out(p) for p in self._repo.list_for_gallery(gallery_id)]

    def get(self, account: Account, photo_id: UUID) -> PhotoOut:
        photo = self._require_photo(account, photo_id)
        return self._to_out(photo)

    async def upload(
        self,
        account: Account,
        gallery_id: UUID,
        file: UploadFile,
    ) -> PhotoOut:
        self._require_gallery(account, gallery_id)
        data = await file.read()
        return self.ingest_bytes(
            organization_id=account.organization_id,
            account_id=account.id,
            gallery_id=gallery_id,
            data=data,
            filename=file.filename or "upload.jpg",
            content_type=file.content_type,
            source="upload",
        )

    def ingest_bytes(
        self,
        *,
        organization_id: UUID,
        account_id: UUID,
        gallery_id: UUID,
        data: bytes,
        filename: str,
        content_type: str | None = None,
        source: str = "upload",
    ) -> PhotoOut:
        """Create a photo from raw bytes (local upload or Drive import)."""
        gallery = self._galleries.get(gallery_id)
        if gallery is None:
            raise NotFoundError("Gallery not found")
        event = self._events.get_for_org(gallery.event_id, organization_id)
        if event is None:
            raise NotFoundError("Gallery not found")

        organization = self._db.get(Organization, organization_id)
        if organization is None:
            raise NotFoundError("Organization not found")

        validated_type = validate_image_bytes(
            data,
            max_size=self._settings.MAX_UPLOAD_SIZE,
            filename=filename,
            content_type=content_type,
        )
        assert_can_upload(self._db, organization, additional_bytes=len(data))

        extension = Path(filename or "upload.jpg").suffix.lower() or ".jpg"
        stored_name = f"{uuid4().hex}{extension}"
        storage_key = (
            f"organizations/{organization_id}/"
            f"events/{gallery.event_id}/"
            f"galleries/{gallery.id}/"
            f"originals/{stored_name}"
        )

        self._storage.put_bytes(key=storage_key, data=data, content_type=validated_type)
        photo = Photo(
            gallery_id=gallery.id,
            uploaded_by=account_id,
            filename=stored_name,
            original_filename=filename or stored_name,
            storage_key=storage_key,
            thumbnail_key=None,
            mime_type=validated_type,
            file_size=len(data),
            width=None,
            height=None,
            status=PhotoStatus.UPLOADED,
        )
        try:
            self._repo.add(photo)
            self._db.commit()
            self._db.refresh(photo)
            enqueue_process_photo(photo.id)
            audit_log(
                "photo.uploaded",
                actor_id=account_id,
                organization_id=organization_id,
                resource_type="photo",
                resource_id=photo.id,
                metadata={
                    "gallery_id": str(gallery.id),
                    "file_size": photo.file_size,
                    "mime_type": validated_type,
                    "source": source,
                },
            )
            return self._to_out(photo)
        except Exception:
            logger.exception("Failed to finalize ingest for gallery_id=%s", gallery_id)
            try:
                self._storage.delete(storage_key)
            except Exception:
                logger.exception("Failed to cleanup storage key=%s", storage_key)
            self._db.rollback()
            raise

    def delete(self, account: Account, photo_id: UUID) -> None:
        photo = self._require_photo(account, photo_id)
        purge_photo_assets([photo], storage=self._storage)
        self._repo.delete(photo)
        self._db.commit()
        audit_log(
            "photo.deleted",
            actor_id=account.id,
            organization_id=account.organization_id,
            resource_type="photo",
            resource_id=photo_id,
        )

    def _to_out(self, photo: Photo) -> PhotoOut:
        expires = self._settings.SIGNED_URL_EXPIRES_SECONDS
        url = self._storage.generate_presigned_url(photo.storage_key, expires_in=expires)
        thumb = None
        if photo.thumbnail_key:
            thumb = self._storage.generate_presigned_url(
                photo.thumbnail_key,
                expires_in=expires,
            )
        return PhotoOut(
            id=photo.id,
            gallery_id=photo.gallery_id,
            uploaded_by=photo.uploaded_by,
            filename=photo.filename,
            original_filename=photo.original_filename,
            mime_type=photo.mime_type,
            file_size=photo.file_size,
            width=photo.width,
            height=photo.height,
            status=photo.status,
            created_at=photo.created_at,
            face_count=photo.face_count,
            faces_indexed_at=photo.faces_indexed_at,
            url=url,
            thumbnail_url=thumb,
        )

    def _require_gallery(self, account: Account, gallery_id: UUID):
        gallery = self._galleries.get(gallery_id)
        if gallery is None:
            raise NotFoundError("Gallery not found")
        event = self._events.get_for_org(gallery.event_id, account.organization_id)
        if event is None:
            raise NotFoundError("Gallery not found")
        return gallery

    def _require_photo(self, account: Account, photo_id: UUID) -> Photo:
        photo = self._repo.get(photo_id)
        if photo is None:
            raise NotFoundError("Photo not found")
        self._require_gallery(account, photo.gallery_id)
        return photo
