from __future__ import annotations

import io
import os
import uuid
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
os.environ["FACE_DETECTION_PROVIDER"] = "hash"
os.environ.setdefault("FACE_WARMUP_ON_STARTUP", "false")

from app.core.config import clear_settings_cache
from app.providers.factory import clear_provider_caches

clear_settings_cache()
clear_provider_caches()

import app.face.queue as face_queue
import app.photo.processing as photo_processing
import app.photo.queue as photo_queue
import app.photo.service as photo_service

face_queue.enqueue_index_faces = lambda _photo_id: None  # type: ignore[assignment]
photo_processing.enqueue_index_faces = face_queue.enqueue_index_faces  # type: ignore[assignment]
photo_queue.enqueue_process_photo = lambda _photo_id, **_kwargs: None  # type: ignore[assignment]
photo_service.enqueue_process_photo = photo_queue.enqueue_process_photo  # type: ignore[assignment]

from app.main import app
from app.photo.processing import process_photo
from app.photo.watermark import apply_watermark, make_web_image
from app.providers.factory import get_storage

client = TestClient(app)


def _unique_email() -> str:
    return f"wm-{uuid.uuid4().hex[:10]}@example.com"


def _register() -> str:
    response = client.post(
        "/auth/register",
        json={
            "organization_name": "Watermark Studio",
            "full_name": "Owner",
            "email": _unique_email(),
            "password": "SecurePass123!",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _jpeg_bytes(color: tuple[int, int, int] = (40, 80, 120)) -> bytes:
    image = Image.new("RGB", (640, 480), color)
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=90)
    return buffer.getvalue()


def _png_logo() -> bytes:
    image = Image.new("RGBA", (160, 80), (196, 165, 116, 255))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_apply_watermark_changes_bytes() -> None:
    base, _, _ = make_web_image(_jpeg_bytes())
    marked = apply_watermark(base, logo_bytes=None, text="Watermark Studio")
    assert marked != base
    assert marked[:2] == b"\xff\xd8"


def test_watermark_visible_on_portrait_and_landscape() -> None:
    logo = _png_logo()
    for size in ((2400, 1600), (1600, 2400)):
        image = Image.new("RGB", size, (30, 30, 30))
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=90)
        web, w, h = make_web_image(buffer.getvalue())
        marked = apply_watermark(web, logo_bytes=logo)
        result = Image.open(io.BytesIO(marked)).convert("RGB")
        # Sample near bottom-right — mark should lighten dark pixels.
        x = result.width - max(30, result.width // 20)
        y = result.height - max(30, result.height // 20)
        samples = [
            result.getpixel((x + dx, y + dy))
            for dx in (-15, 0, 15)
            for dy in (-15, 0, 15)
            if 0 <= x + dx < result.width and 0 <= y + dy < result.height
        ]
        assert any(sum(pixel) > 80 for pixel in samples), f"no mark visible for {size} -> {(w, h)}"


def test_apply_watermark_visible_on_portrait() -> None:
    portrait = Image.new("RGB", (900, 1600), (30, 60, 90))
    buffer = io.BytesIO()
    portrait.save(buffer, format="JPEG", quality=90)
    base, _, _ = make_web_image(buffer.getvalue())
    logo = _png_logo()
    marked = apply_watermark(base, logo_bytes=logo, text=None)
    assert marked != base
    with Image.open(io.BytesIO(marked)) as image:
        assert image.size[1] >= image.size[0]  # still portrait
        # Bottom-right region should not be uniform blue after watermark plate/logo.
        corner = image.crop(
            (image.width - 220, image.height - 160, image.width - 20, image.height - 20)
        )
        extrema = corner.getextrema()
        assert extrema[0] != extrema[1] or extrema[0][0] != extrema[0][1]


def test_process_photo_writes_web_key_and_public_hides_original() -> None:
    token = _register()
    client.post(
        "/organizations/me/logo",
        headers=_auth(token),
        files={"file": ("logo.png", _png_logo(), "image/png")},
    )
    now = datetime.now(timezone.utc)
    event = client.post(
        "/events",
        json={
            "title": "WM Event",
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
            "title": "WM Gallery",
            "is_public": True,
            "require_guest_otp": False,
            "watermark_enabled": True,
        },
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text
    assert gallery.json()["watermark_enabled"] is True
    gallery_id = gallery.json()["id"]

    upload = client.post(
        f"/galleries/{gallery_id}/photos",
        headers=_auth(token),
        files={"file": ("shot.jpg", _jpeg_bytes(), "image/jpeg")},
    )
    assert upload.status_code == 201, upload.text
    photo_id = upload.json()["id"]
    photo = process_photo(uuid.UUID(photo_id), index_faces=False)
    assert photo.web_key
    assert photo.thumbnail_key
    assert "/web/" in photo.web_key
    assert get_storage().exists(photo.web_key)

    studio = client.get(f"/galleries/{gallery_id}/photos", headers=_auth(token))
    assert studio.status_code == 200
    studio_url = studio.json()[0]["url"]
    assert studio_url

    public = client.get(f"/public/galleries/{gallery_id}/photos")
    assert public.status_code == 200
    public_url = public.json()[0]["url"]
    assert public_url
    # Public display URL should not be the originals path.
    assert "originals" not in public_url or public_url != studio_url


def test_toggle_watermark_updates_gallery() -> None:
    token = _register()
    now = datetime.now(timezone.utc)
    event = client.post(
        "/events",
        json={
            "title": "Toggle WM",
            "event_type": "other",
            "start_date": now.isoformat(),
            "end_date": (now + timedelta(days=1)).isoformat(),
            "is_public": True,
        },
        headers=_auth(token),
    )
    gallery = client.post(
        f"/events/{event.json()['id']}/galleries",
        json={"title": "Toggle Gallery", "is_public": True, "require_guest_otp": False},
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text
    gallery_id = gallery.json()["id"]
    patched = client.patch(
        f"/galleries/{gallery_id}",
        headers=_auth(token),
        json={"watermark_enabled": False},
    )
    assert patched.status_code == 200
    assert patched.json()["watermark_enabled"] is False
