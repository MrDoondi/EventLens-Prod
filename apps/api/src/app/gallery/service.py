from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.account.models import Account
from app.common.slug import slugify
from app.core.audit import audit_log
from app.core.config import get_settings
from app.core.enums import PhotoStatus
from app.core.exceptions import ConflictError, NotFoundError
from app.events.models import Event
from app.events.repository import EventRepository
from app.events.status import sync_status_with_public
from app.face.queue import enqueue_index_faces
from app.gallery.models import Gallery
from app.gallery.repository import GalleryRepository
from app.gallery.schemas import FaceReindexOut, GalleryCreate, GalleryOut, GalleryUpdate
from app.organization.models import Organization
from app.organization.service import logo_signed_url
from app.photo.cleanup import purge_photo_assets
from app.photo.queue import enqueue_process_photo
from app.photo.repository import PhotoRepository


class GalleryService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._events = EventRepository(db)
        self._repo = GalleryRepository(db)

    def list_for_event(self, account: Account, event_id: UUID) -> list[GalleryOut]:
        event = self._require_event(account, event_id)
        return [self._to_out(g, event) for g in self._repo.list_for_event(event_id)]

    def get(self, account: Account, gallery_id: UUID) -> GalleryOut:
        gallery, event = self._require_gallery_with_event(account, gallery_id)
        return self._to_out(gallery, event)

    def create(self, account: Account, event_id: UUID, data: GalleryCreate) -> GalleryOut:
        event = self._require_event(account, event_id)
        slug = slugify(data.slug or data.title)
        if self._repo.get_by_event_slug(event_id, slug):
            raise ConflictError("Gallery slug already exists on this event")
        if data.is_public and not event.is_public:
            event.is_public = True
            sync_status_with_public(event)
        gallery = Gallery(
            event_id=event_id,
            title=data.title.strip(),
            slug=slug,
            description=data.description,
            sort_order=data.sort_order,
            is_public=data.is_public,
            require_guest_otp=data.require_guest_otp,
            watermark_enabled=data.watermark_enabled,
            guest_expires_at=data.guest_expires_at,
        )
        self._repo.add(gallery)
        self._db.commit()
        self._db.refresh(gallery)
        self._db.refresh(event)
        audit_log(
            "gallery.created",
            actor_id=account.id,
            organization_id=account.organization_id,
            resource_type="gallery",
            resource_id=gallery.id,
            metadata={"is_public": gallery.is_public, "event_is_public": event.is_public},
        )
        return self._to_out(gallery, event)

    def update(self, account: Account, gallery_id: UUID, data: GalleryUpdate) -> GalleryOut:
        gallery, event = self._require_gallery_with_event(account, gallery_id)
        previous_watermark = gallery.watermark_enabled
        payload = data.model_dump(exclude_unset=True)
        for key, value in payload.items():
            setattr(gallery, key, value)
        # Guest portal requires both event + gallery public. Publishing a gallery
        # auto-publishes its parent event so share links actually work.
        if gallery.is_public and not event.is_public:
            event.is_public = True
            sync_status_with_public(event)
        self._db.commit()
        self._db.refresh(gallery)
        self._db.refresh(event)
        if (
            "watermark_enabled" in payload
            and gallery.watermark_enabled != previous_watermark
        ):
            self._reprocess_web_derivatives(gallery.id)
        audit_log(
            "gallery.updated",
            actor_id=account.id,
            organization_id=account.organization_id,
            resource_type="gallery",
            resource_id=gallery.id,
            metadata={
                "is_public": gallery.is_public,
                "event_is_public": event.is_public,
                "event_status": getattr(event.status, "value", str(event.status)),
                "watermark_enabled": gallery.watermark_enabled,
            },
        )
        return self._to_out(gallery, event)

    def delete(self, account: Account, gallery_id: UUID) -> None:
        gallery, _event = self._require_gallery_with_event(account, gallery_id)
        photos = PhotoRepository(self._db).list_for_gallery(gallery.id)
        purge_photo_assets(photos)
        self._repo.delete(gallery)
        self._db.commit()
        audit_log(
            "gallery.deleted",
            actor_id=account.id,
            organization_id=account.organization_id,
            resource_type="gallery",
            resource_id=gallery_id,
        )

    def reindex_faces(self, account: Account, gallery_id: UUID) -> FaceReindexOut:
        gallery, event = self._require_gallery_with_event(account, gallery_id)
        photos = PhotoRepository(self._db).list_for_gallery(gallery.id)
        queued = 0
        for photo in photos:
            if photo.status != PhotoStatus.READY:
                continue
            enqueue_index_faces(photo.id)
            queued += 1
        provider = get_settings().FACE_DETECTION_PROVIDER
        stats = self._face_stats(photos)
        audit_log(
            "gallery.faces_reindex_queued",
            actor_id=account.id,
            organization_id=account.organization_id,
            resource_type="gallery",
            resource_id=gallery.id,
            metadata={"queued": queued, "face_provider": provider},
        )
        return FaceReindexOut(
            gallery_id=gallery.id,
            queued=queued,
            face_provider=provider,
            photos_ready=stats["photos_ready"],
            photos_indexed=stats["photos_indexed"],
            faces_total=stats["faces_total"],
        )

    def _reprocess_web_derivatives(self, gallery_id: UUID) -> int:
        photos = PhotoRepository(self._db).list_for_gallery(gallery_id)
        queued = 0
        for photo in photos:
            if photo.status != PhotoStatus.READY:
                continue
            enqueue_process_photo(photo.id, index_faces=False)
            queued += 1
        return queued

    def _face_stats(self, photos: list) -> dict[str, int]:
        ready = [p for p in photos if p.status == PhotoStatus.READY]
        indexed = [p for p in ready if p.face_count is not None]
        return {
            "photos_ready": len(ready),
            "photos_indexed": len(indexed),
            "faces_total": sum(int(p.face_count or 0) for p in indexed),
        }

    def _to_out(self, gallery: Gallery, event: Event) -> GalleryOut:
        photos = PhotoRepository(self._db).list_for_gallery(gallery.id)
        stats = self._face_stats(photos)
        org = self._db.get(Organization, event.organization_id)
        return GalleryOut(
            id=gallery.id,
            event_id=gallery.event_id,
            title=gallery.title,
            slug=gallery.slug,
            description=gallery.description,
            cover_image=gallery.cover_image,
            sort_order=gallery.sort_order,
            is_public=gallery.is_public,
            require_guest_otp=gallery.require_guest_otp,
            watermark_enabled=gallery.watermark_enabled,
            guest_expires_at=gallery.guest_expires_at,
            event_is_public=event.is_public,
            guest_access_ready=bool(gallery.is_public and event.is_public),
            guest_unlocked=True,
            organization_name=org.name if org else None,
            organization_logo_url=logo_signed_url(org) if org else None,
            photos_ready=stats["photos_ready"],
            photos_indexed=stats["photos_indexed"],
            faces_total=stats["faces_total"],
        )

    def _require_event(self, account: Account, event_id: UUID) -> Event:
        event = self._events.get_for_org(event_id, account.organization_id)
        if event is None:
            raise NotFoundError("Event not found")
        return event

    def _require_gallery_with_event(
        self,
        account: Account,
        gallery_id: UUID,
    ) -> tuple[Gallery, Event]:
        gallery = self._repo.get(gallery_id)
        if gallery is None:
            raise NotFoundError("Gallery not found")
        event = self._events.get_for_org(gallery.event_id, account.organization_id)
        if event is None:
            raise NotFoundError("Gallery not found")
        return gallery, event
