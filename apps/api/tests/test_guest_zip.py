from __future__ import annotations

import io
import os
import uuid
import zipfile
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from PIL import Image

os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://eventlens:eventlens@postgres:5432/eventlens",
)
os.environ.setdefault("REDIS_URL", "redis://redis:6379/0")
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("JWT_SECRET", "change-me-phase0-dev-secret-min-32-chars!!")
os.environ.setdefault("STORAGE_ACCESS_KEY", "minio")
os.environ.setdefault("STORAGE_SECRET_KEY", "minioadmin")
os.environ.setdefault("STORAGE_ENDPOINT_URL", "http://minio:9000")
os.environ.setdefault("QDRANT_URL", "http://qdrant:6333")
os.environ.setdefault("FACE_DETECTION_PROVIDER", "off")
os.environ.setdefault("FACE_WARMUP_ON_STARTUP", "false")
os.environ["SMS_PROVIDER"] = "memory"

from app.core.config import clear_settings_cache
from app.providers.factory import clear_provider_caches
from app.providers.sms_console import MemorySmsBackend

clear_settings_cache()
clear_provider_caches()
MemorySmsBackend.last_code = None

import app.face.queue as face_queue
import app.photo.processing as photo_processing
import app.photo.queue as photo_queue
import app.photo.service as photo_service
from app.main import app
from app.photo.processing import process_photo

face_queue.enqueue_index_faces = lambda _photo_id: None  # type: ignore[assignment]
photo_processing.enqueue_index_faces = face_queue.enqueue_index_faces  # type: ignore[assignment]
photo_queue.enqueue_process_photo = lambda _photo_id, **_kwargs: None  # type: ignore[assignment]
photo_service.enqueue_process_photo = photo_queue.enqueue_process_photo  # type: ignore[assignment]

client = TestClient(app)


def _unique_email() -> str:
    return f"zip-{uuid.uuid4().hex[:10]}@example.com"


def _register() -> str:
    response = client.post(
        "/auth/register",
        json={
            "organization_name": "ZIP Org",
            "full_name": "Owner",
            "email": _unique_email(),
            "password": "SecurePass123!",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _jpeg_bytes(color: tuple[int, int, int] = (40, 90, 140)) -> bytes:
    image = Image.new("RGB", (320, 240), color=color)
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=90)
    return buffer.getvalue()


def _gallery_with_photos(token: str, *, require_otp: bool = False) -> tuple[str, list[str]]:
    now = datetime.now(timezone.utc)
    suffix = uuid.uuid4().hex[:8]
    event = client.post(
        "/events",
        json={
            "title": f"ZIP Event {suffix}",
            "event_type": "wedding",
            "start_date": now.isoformat(),
            "end_date": (now + timedelta(days=1)).isoformat(),
            "is_public": True,
        },
        headers=_auth(token),
    )
    assert event.status_code == 201, event.text
    gallery = client.post(
        f"/events/{event.json()['id']}/galleries",
        json={
            "title": f"ZIP Gallery {suffix}",
            "is_public": True,
            "require_guest_otp": require_otp,
            "watermark_enabled": True,
        },
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text
    gallery_id = gallery.json()["id"]

    photo_ids: list[str] = []
    for index, color in enumerate([(12, 80, 160), (160, 40, 40)]):
        upload = client.post(
            f"/galleries/{gallery_id}/photos",
            headers=_auth(token),
            files={"file": (f"shot-{index}.jpg", _jpeg_bytes(color), "image/jpeg")},
        )
        assert upload.status_code == 201, upload.text
        photo_id = upload.json()["id"]
        process_photo(uuid.UUID(photo_id), index_faces=False)
        photo_ids.append(photo_id)
    return gallery_id, photo_ids


def test_download_zip_returns_web_derivatives() -> None:
    token = _register()
    gallery_id, photo_ids = _gallery_with_photos(token)

    response = client.post(
        f"/public/galleries/{gallery_id}/download-zip",
        json={"photo_ids": photo_ids},
    )
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("application/zip")
    assert "attachment" in response.headers.get("content-disposition", "")

    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        names = archive.namelist()
        assert len(names) == 2
        for name in names:
            data = archive.read(name)
            assert len(data) > 100
            with Image.open(io.BytesIO(data)) as image:
                assert image.format == "JPEG"


def test_download_zip_requires_guest_otp() -> None:
    token = _register()
    gallery_id, photo_ids = _gallery_with_photos(token, require_otp=True)

    blocked = client.post(
        f"/public/galleries/{gallery_id}/download-zip",
        json={"photo_ids": photo_ids},
    )
    assert blocked.status_code == 401
    assert blocked.json()["error"]["code"] == "guest_otp_required"

    MemorySmsBackend.last_code = None
    request = client.post(
        f"/public/galleries/{gallery_id}/otp/request",
        json={"phone": "9876543210", "notify_opt_in": False},
    )
    assert request.status_code == 200, request.text
    assert MemorySmsBackend.last_code is not None
    verify = client.post(
        f"/public/galleries/{gallery_id}/otp/verify",
        json={"phone": "9876543210", "code": MemorySmsBackend.last_code},
    )
    assert verify.status_code == 200, verify.text
    guest = verify.json()["guest_session_token"]

    ok = client.post(
        f"/public/galleries/{gallery_id}/download-zip",
        json={"photo_ids": photo_ids[:1]},
        headers={"X-Guest-Session": guest},
    )
    assert ok.status_code == 200, ok.text
    with zipfile.ZipFile(io.BytesIO(ok.content)) as archive:
        assert len(archive.namelist()) == 1


def test_download_zip_rejects_foreign_photo_ids() -> None:
    token = _register()
    gallery_id, photo_ids = _gallery_with_photos(token)
    _other_gallery, other_photos = _gallery_with_photos(token)

    response = client.post(
        f"/public/galleries/{gallery_id}/download-zip",
        json={"photo_ids": [other_photos[0], photo_ids[0]]},
    )
    assert response.status_code == 200, response.text
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        # Only photos belonging to this gallery are packed.
        assert len(archive.namelist()) == 1


def test_download_zip_accepts_up_to_fifty_ids() -> None:
    from pydantic import ValidationError

    from app.public.schemas import GuestZipDownloadIn

    ids = [uuid.uuid4() for _ in range(50)]
    GuestZipDownloadIn(photo_ids=ids)
    try:
        GuestZipDownloadIn(photo_ids=[*ids, uuid.uuid4()])
        raise AssertionError("expected ValidationError for 51 photo_ids")
    except ValidationError:
        pass
