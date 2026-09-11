from __future__ import annotations

import asyncio
import logging
import re
import zipfile
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.audit import audit_log
from app.core.config import get_settings
from app.core.enums import PhotoStatus
from app.core.exceptions import (
    EventLensError,
    FaceNotDetectedError,
    GuestOtpRequiredError,
    InvalidOtpError,
    NotFoundError,
)
from app.events.models import Event
from app.events.schemas import EventOut
from app.face.quality import filter_quality_faces
from app.gallery.guest_models import GalleryGuest
from app.gallery.models import Gallery
from app.gallery.repository import GalleryRepository
from app.gallery.schemas import GalleryOut
from app.organization.models import Organization
from app.organization.service import logo_signed_url
from app.photo.models import Photo
from app.photo.repository import PhotoRepository
from app.photo.schemas import PhotoOut
from app.ports.face_embedder import FaceEmbedder
from app.ports.sms import SmsBackend
from app.ports.storage import StorageBackend
from app.ports.vector_store import VectorStore
from app.providers.factory import get_face_embedder, get_sms_backend, get_storage, get_vector_store
from app.public.otp_store import GuestOtpStore, GuestSession, normalize_phone_e164
from app.validators.image import validate_image_bytes

logger = logging.getLogger("eventlens.face.search")

GUEST_SESSION_HEADER = "X-Guest-Session"

# Self-serve v1: guests get watermarked web ZIP only. Flip when OTP/payments return.
GUEST_HD_ZIP_ENABLED = False


def _guest_zip_photo_cap() -> int:
    """Max photos per guest ZIP — aligned with find-me FACE_MATCH_LIMIT."""
    return max(1, int(get_settings().FACE_MATCH_LIMIT))


class PublicService:
    def __init__(
        self,
        db: Session,
        *,
        embedder: FaceEmbedder | None = None,
        vector_store: VectorStore | None = None,
        storage: StorageBackend | None = None,
        sms: SmsBackend | None = None,
        otp_store: GuestOtpStore | None = None,
    ) -> None:
        self._db = db
        self._galleries = GalleryRepository(db)
        self._photos = PhotoRepository(db)
        self._embedder = embedder or get_face_embedder()
        self._vectors = vector_store or get_vector_store()
        self._storage = storage or get_storage()
        self._sms = sms or get_sms_backend()
        self._otp = otp_store or GuestOtpStore()
        self._settings = get_settings()

    def get_event(self, event_id: UUID) -> EventOut:
        event = self._db.get(Event, event_id)
        if event is None or not event.is_public:
            raise NotFoundError("Event not found")
        return EventOut.model_validate(event)

    def list_galleries(self, event_id: UUID) -> list[GalleryOut]:
        event = self._db.get(Event, event_id)
        if event is None or not event.is_public:
            raise NotFoundError("Event not found")
        galleries = [
            g
            for g in self._galleries.list_for_event(event_id)
            if g.is_public and not self._guest_link_expired(g)
        ]
        return [self._gallery_out(g, event, unlocked=False) for g in galleries]

    def get_gallery(self, gallery_id: UUID, guest_token: str | None = None) -> GalleryOut:
        gallery = self._require_public_gallery(gallery_id)
        event = self._db.get(Event, gallery.event_id)
        assert event is not None
        unlocked = self._is_unlocked(gallery, guest_token)
        return self._gallery_out(gallery, event, unlocked=unlocked)

    def list_photos(self, gallery_id: UUID, guest_token: str | None = None) -> list[PhotoOut]:
        gallery = self._require_public_gallery(gallery_id)
        self._require_guest_access(gallery, guest_token)
        photos = [
            p
            for p in self._photos.list_for_gallery(gallery_id)
            if p.status == PhotoStatus.READY
        ]
        return [self._photo_out(p) for p in photos]

    def request_otp(
        self,
        gallery_id: UUID,
        *,
        phone: str,
        notify_opt_in: bool = True,
    ) -> dict:
        gallery = self._require_public_gallery(gallery_id)
        if not gallery.require_guest_otp:
            # Still accept so UI can recover if toggle flipped mid-flow.
            pass
        try:
            phone_e164 = normalize_phone_e164(
                phone,
                default_region=self._settings.GUEST_OTP_DEFAULT_REGION,
            )
        except ValueError as exc:
            raise InvalidOtpError(str(exc)) from exc

        code = self._otp.issue_otp(
            gallery_id=gallery_id,
            phone_e164=phone_e164,
            notify_opt_in=notify_opt_in,
        )
        self._sms.send_otp(phone_e164=phone_e164, code=code)
        audit_log(
            "gallery.guest_otp_requested",
            resource_type="gallery",
            resource_id=gallery_id,
            metadata={"phone_suffix": phone_e164[-4:], "notify_opt_in": notify_opt_in},
        )
        return {
            "phone_e164": phone_e164,
            "expires_in_seconds": self._settings.GUEST_OTP_TTL_SECONDS,
            "message": "If this gallery is available, a code was sent.",
        }

    def verify_otp(
        self,
        gallery_id: UUID,
        *,
        phone: str,
        code: str,
    ) -> dict:
        self._require_public_gallery(gallery_id)
        try:
            phone_e164 = normalize_phone_e164(
                phone,
                default_region=self._settings.GUEST_OTP_DEFAULT_REGION,
            )
        except ValueError as exc:
            raise InvalidOtpError(str(exc)) from exc

        notify_opt_in = self._otp.verify_otp(
            gallery_id=gallery_id,
            phone_e164=phone_e164,
            code=code,
        )
        if notify_opt_in is None:
            raise InvalidOtpError()

        guest = (
            self._db.query(GalleryGuest)
            .filter(
                GalleryGuest.gallery_id == gallery_id,
                GalleryGuest.phone_e164 == phone_e164,
            )
            .one_or_none()
        )
        now = datetime.now(timezone.utc)
        if guest is None:
            guest = GalleryGuest(
                gallery_id=gallery_id,
                phone_e164=phone_e164,
                notify_opt_in=notify_opt_in,
                verified_at=now,
            )
            self._db.add(guest)
        else:
            guest.notify_opt_in = notify_opt_in
            guest.verified_at = now
        self._db.commit()
        self._db.refresh(guest)

        token = self._otp.issue_session(
            gallery_id=gallery_id,
            phone_e164=phone_e164,
            guest_id=guest.id,
        )
        audit_log(
            "gallery.guest_otp_verified",
            resource_type="gallery",
            resource_id=gallery_id,
            metadata={"guest_id": str(guest.id), "phone_suffix": phone_e164[-4:]},
        )
        return {
            "guest_session_token": token,
            "phone_e164": phone_e164,
            "expires_in_seconds": self._settings.GUEST_SESSION_TTL_SECONDS,
        }

    async def find_me(
        self,
        gallery_id: UUID,
        file: UploadFile,
        guest_token: str | None = None,
    ) -> dict:
        gallery = self._require_public_gallery(gallery_id)
        self._require_guest_access(gallery, guest_token)
        data = await file.read()
        validate_image_bytes(
            data,
            max_size=self._settings.MAX_UPLOAD_SIZE,
            filename=file.filename,
            content_type=file.content_type,
        )
        suffix = Path(file.filename or "selfie.jpg").suffix or ".jpg"
        with NamedTemporaryFile(suffix=suffix) as temp:
            temp.write(data)
            temp.flush()
            image_path = Path(temp.name)
            # InsightFace is CPU-bound; keep the event loop free for other requests.
            raw_faces = await asyncio.to_thread(
                self._embedder.detect_and_embed,
                image_path,
            )
            faces = filter_quality_faces(raw_faces)

        if not faces:
            if raw_faces:
                raise FaceNotDetectedError(
                    "No clear face detected. Use a well-lit, front-facing selfie."
                )
            raise FaceNotDetectedError()

        query = max(faces, key=lambda face: face.det_score)
        hits = self._vectors.search(
            gallery_id=gallery_id,
            embedding=query.embedding,
            limit=self._settings.FACE_MATCH_LIMIT,
            score_threshold=self._settings.FACE_MATCH_SCORE_THRESHOLD,
        )

        best_by_photo: dict[UUID, tuple[float, int | None]] = {}
        for hit in hits:
            current = best_by_photo.get(hit.photo_id)
            if current is None or hit.score > current[0]:
                best_by_photo[hit.photo_id] = (hit.score, hit.face_index)

        photos_by_id = {
            p.id: p
            for p in self._photos.list_for_gallery(gallery_id)
            if p.status == PhotoStatus.READY
        }
        ordered = sorted(best_by_photo.items(), key=lambda item: item[1][0], reverse=True)
        photos = [
            self._photo_out(photos_by_id[photo_id])
            for photo_id, _ in ordered
            if photo_id in photos_by_id
        ]
        matches = [
            {
                "photo_id": photo_id,
                "score": score,
                "face_index": face_index,
            }
            for photo_id, (score, face_index) in ordered
            if photo_id in photos_by_id
        ]

        audit_log(
            "gallery.face_search",
            resource_type="gallery",
            resource_id=gallery_id,
            metadata={"match_count": len(photos), "query_face_count": len(faces)},
        )
        return {"photos": photos, "matches": matches}

    def build_photos_zip(
        self,
        gallery_id: UUID,
        photo_ids: list[UUID],
        guest_token: str | None = None,
    ) -> tuple[bytes, str]:
        """Return (zip_bytes, download_filename) of watermarked web derivatives."""
        gallery = self._require_public_gallery(gallery_id)
        self._require_guest_access(gallery, guest_token)

        # Preserve request order; drop duplicates.
        ordered_ids: list[UUID] = []
        seen: set[UUID] = set()
        for photo_id in photo_ids:
            if photo_id in seen:
                continue
            seen.add(photo_id)
            ordered_ids.append(photo_id)
            if len(ordered_ids) >= _guest_zip_photo_cap():
                break

        photos = self._photos.list_by_ids_for_gallery(gallery_id, ordered_ids)
        by_id = {p.id: p for p in photos if p.status == PhotoStatus.READY}
        if not by_id:
            raise EventLensError(
                "No downloadable photos found.",
                code="no_photos",
                status_code=400,
            )

        buffer = BytesIO()
        used_names: set[str] = set()
        packed = 0
        with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
            for photo_id in ordered_ids:
                photo = by_id.get(photo_id)
                if photo is None:
                    continue
                key = photo.web_key or photo.thumbnail_key
                if not key:
                    continue
                try:
                    data = self._storage.get_bytes(key)
                except Exception:
                    logger.exception("zip skip missing key photo_id=%s key=%s", photo.id, key)
                    continue
                name = _zip_entry_name(photo.original_filename or photo.filename, used_names)
                archive.writestr(name, data)
                packed += 1

        if packed == 0:
            raise EventLensError(
                "Photos are still processing. Try again in a moment.",
                code="photos_not_ready",
                status_code=409,
            )

        audit_log(
            "gallery.guest_zip_downloaded",
            resource_type="gallery",
            resource_id=gallery_id,
            metadata={"requested": len(ordered_ids), "packed": packed},
        )
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", gallery.title).strip("-").lower() or "gallery"
        return buffer.getvalue(), f"{slug}-photos.zip"

    def build_hd_photos_zip(
        self,
        gallery_id: UUID,
        photo_ids: list[UUID],
        guest_token: str | None = None,
    ) -> tuple[bytes, str]:
        """Return ZIP of unmarked originals.

        Disabled for self-serve v1 while guest OTP is deferred — a public link
        must not expose unmarked HD. Set GUEST_HD_ZIP_ENABLED when OTP/payments return.
        """
        if not GUEST_HD_ZIP_ENABLED:
            raise EventLensError(
                "HD downloads are not available on the guest portal.",
                code="hd_not_available",
                status_code=403,
            )

        gallery = self._require_public_gallery(gallery_id)
        session = None
        if gallery.require_guest_otp:
            session = self._require_verified_guest(gallery, guest_token)
        else:
            self._require_guest_access(gallery, guest_token)

        ordered_ids: list[UUID] = []
        seen: set[UUID] = set()
        for photo_id in photo_ids:
            if photo_id in seen:
                continue
            seen.add(photo_id)
            ordered_ids.append(photo_id)
            if len(ordered_ids) >= _guest_zip_photo_cap():
                break

        photos = self._photos.list_by_ids_for_gallery(gallery_id, ordered_ids)
        by_id = {p.id: p for p in photos if p.status == PhotoStatus.READY}
        if not by_id:
            raise EventLensError(
                "No downloadable photos found.",
                code="no_photos",
                status_code=400,
            )

        buffer = BytesIO()
        used_names: set[str] = set()
        packed = 0
        with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
            for photo_id in ordered_ids:
                photo = by_id.get(photo_id)
                if photo is None:
                    continue
                key = photo.storage_key
                if not key:
                    continue
                try:
                    data = self._storage.get_bytes(key)
                except Exception:
                    logger.exception(
                        "hd zip skip missing key photo_id=%s key=%s",
                        photo.id,
                        key,
                    )
                    continue
                name = _zip_entry_name(photo.original_filename or photo.filename, used_names)
                archive.writestr(name, data)
                packed += 1

        if packed == 0:
            raise EventLensError(
                "Photos are still processing. Try again in a moment.",
                code="photos_not_ready",
                status_code=409,
            )

        audit_log(
            "gallery.guest_hd_zip_downloaded",
            resource_type="gallery",
            resource_id=gallery_id,
            metadata={
                "requested": len(ordered_ids),
                "packed": packed,
                "guest_id": str(session.guest_id) if session else None,
                "phone_suffix": session.phone_e164[-4:] if session else None,
            },
        )
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", gallery.title).strip("-").lower() or "gallery"
        return buffer.getvalue(), f"{slug}-hd.zip"

    def _require_public_gallery(self, gallery_id: UUID) -> Gallery:
        gallery = self._galleries.get(gallery_id)
        if gallery is None or not gallery.is_public:
            raise NotFoundError("Gallery not found")
        event = self._db.get(Event, gallery.event_id)
        if event is None or not event.is_public:
            raise NotFoundError("Gallery not found")
        if self._guest_link_expired(gallery):
            raise NotFoundError("Gallery not found")
        return gallery

    def _guest_link_expired(self, gallery: Gallery) -> bool:
        expires = gallery.guest_expires_at
        if expires is None:
            return False
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) > expires

    def _session_for(
        self,
        gallery: Gallery,
        guest_token: str | None,
    ) -> GuestSession | None:
        session = self._otp.resolve_session(guest_token)
        if session is None:
            return None
        if session.gallery_id != gallery.id:
            return None
        return session

    def _is_unlocked(self, gallery: Gallery, guest_token: str | None) -> bool:
        if not gallery.require_guest_otp:
            return True
        return self._session_for(gallery, guest_token) is not None

    def _require_guest_access(self, gallery: Gallery, guest_token: str | None) -> None:
        if not self._is_unlocked(gallery, guest_token):
            raise GuestOtpRequiredError()

    def _require_verified_guest(
        self,
        gallery: Gallery,
        guest_token: str | None,
    ) -> GuestSession:
        """HD downloads need a verified phone session when OTP is required."""
        session = self._session_for(gallery, guest_token)
        if session is None:
            raise GuestOtpRequiredError(
                "Verify your phone to download HD originals.",
            )
        return session

    def _gallery_out(
        self,
        gallery: Gallery,
        event: Event,
        *,
        unlocked: bool,
    ) -> GalleryOut:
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
            guest_unlocked=unlocked,
            organization_name=org.name if org else None,
            organization_logo_url=logo_signed_url(org, storage=self._storage) if org else None,
        )

    def _photo_out(self, photo: Photo) -> PhotoOut:
        expires = self._settings.SIGNED_URL_EXPIRES_SECONDS
        # Guests get the web display derivative when ready. Never use the tiny
        # thumbnail as the lightbox source — fall back to original until web exists.
        display_key = photo.web_key or photo.storage_key
        url = self._storage.generate_presigned_url(display_key, expires_in=expires)
        thumb = None
        if photo.thumbnail_key:
            thumb = self._storage.generate_presigned_url(
                photo.thumbnail_key,
                expires_in=expires,
            )
        elif photo.web_key:
            thumb = url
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


def _zip_entry_name(original: str, used: set[str]) -> str:
    base = Path(original).name or "photo.jpg"
    base = re.sub(r"[^\w.\-]+", "_", base).strip("._") or "photo.jpg"
    if "." not in base:
        base = f"{base}.jpg"
    stem, suffix = base.rsplit(".", 1)
    candidate = base
    n = 2
    while candidate.lower() in used:
        candidate = f"{stem}-{n}.{suffix}"
        n += 1
    used.add(candidate.lower())
    return candidate
