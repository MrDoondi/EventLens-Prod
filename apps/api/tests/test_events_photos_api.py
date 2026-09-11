from __future__ import annotations

import io
import os
import time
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

from app.core.config import clear_settings_cache

clear_settings_cache()

from app.main import app
from app.photo.processing import process_photo
from app.providers.factory import get_storage

client = TestClient(app)


def _unique_email() -> str:
    return f"phase3-{uuid.uuid4().hex[:10]}@example.com"


def _register(org_name: str = "Phase3 Org") -> str:
    response = client.post(
        "/auth/register",
        json={
            "organization_name": org_name,
            "full_name": "Owner",
            "email": _unique_email(),
            "password": "SecurePass123!",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _event_payload(**overrides):
    now = datetime.now(timezone.utc)
    payload = {
        "title": "Wedding Day",
        "description": "Main ceremony",
        "event_type": "wedding",
        "start_date": now.isoformat(),
        "end_date": (now + timedelta(days=1)).isoformat(),
        "is_public": False,
    }
    payload.update(overrides)
    return payload


def _jpeg_bytes(color: tuple[int, int, int] = (40, 120, 200)) -> bytes:
    image = Image.new("RGB", (320, 240), color=color)
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


def test_event_gallery_crud_and_tenant_isolation() -> None:
    token_a = _register("Org A Photos")
    token_b = _register("Org B Photos")

    created = client.post("/events", json=_event_payload(), headers=_auth(token_a))
    assert created.status_code == 201, created.text
    event_id = created.json()["id"]

    listed = client.get("/events", headers=_auth(token_a))
    assert listed.status_code == 200
    assert any(item["id"] == event_id for item in listed.json())

    foreign = client.get(f"/events/{event_id}", headers=_auth(token_b))
    assert foreign.status_code == 404

    gallery = client.post(
        f"/events/{event_id}/galleries",
        json={"title": "Ceremony", "is_public": False},
        headers=_auth(token_a),
    )
    assert gallery.status_code == 201, gallery.text
    gallery_id = gallery.json()["id"]

    foreign_gallery = client.get(f"/galleries/{gallery_id}", headers=_auth(token_b))
    assert foreign_gallery.status_code == 404

    updated = client.patch(
        f"/galleries/{gallery_id}",
        json={"title": "Ceremony Updated"},
        headers=_auth(token_a),
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Ceremony Updated"

    start = datetime.now(timezone.utc)
    end = start + timedelta(days=2)
    patched_event = client.patch(
        f"/events/{event_id}",
        json={
            "title": "Wedding Weekend",
            "event_type": "reception",
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        },
        headers=_auth(token_a),
    )
    assert patched_event.status_code == 200, patched_event.text
    body = patched_event.json()
    assert body["title"] == "Wedding Weekend"
    assert body["event_type"] == "reception"

    bad_dates = client.patch(
        f"/events/{event_id}",
        json={
            "start_date": end.isoformat(),
            "end_date": start.isoformat(),
        },
        headers=_auth(token_a),
    )
    assert bad_dates.status_code == 400


def test_photo_upload_process_signed_url_and_delete() -> None:
    token = _register("Upload Org")
    event = client.post("/events", json=_event_payload(), headers=_auth(token))
    assert event.status_code == 201, event.text
    event_id = event.json()["id"]

    gallery = client.post(
        f"/events/{event_id}/galleries",
        json={"title": "Reception"},
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text
    gallery_id = gallery.json()["id"]

    upload = client.post(
        f"/galleries/{gallery_id}/photos",
        headers=_auth(token),
        files={"file": ("shot.jpg", _jpeg_bytes(), "image/jpeg")},
    )
    assert upload.status_code == 201, upload.text
    photo = upload.json()
    assert photo["status"] == "uploaded"
    assert photo["url"]
    photo_id = photo["id"]

    # Process synchronously (worker may lag in tests)
    processed = process_photo(uuid.UUID(photo_id))
    assert processed.status.value == "ready"
    assert processed.thumbnail_key

    storage = get_storage()
    assert storage.exists(processed.storage_key)
    assert storage.exists(processed.thumbnail_key)

    detail = client.get(f"/photos/{photo_id}", headers=_auth(token))
    assert detail.status_code == 200
    body = detail.json()
    assert body["status"] == "ready"
    assert body["thumbnail_url"]
    assert body["width"] == 320
    assert body["height"] == 240

    listed = client.get(f"/galleries/{gallery_id}/photos", headers=_auth(token))
    assert listed.status_code == 200
    assert any(item["id"] == photo_id for item in listed.json())

    deleted = client.delete(f"/photos/{photo_id}", headers=_auth(token))
    assert deleted.status_code == 204
    # Eventually consistent delete on MinIO
    for _ in range(5):
        if not storage.exists(processed.storage_key) and not storage.exists(
            processed.thumbnail_key
        ):
            break
        time.sleep(0.2)
    assert not storage.exists(processed.storage_key)
    assert not storage.exists(processed.thumbnail_key)


def test_invalid_image_rejected() -> None:
    token = _register("Bad Image Org")
    event = client.post("/events", json=_event_payload(), headers=_auth(token))
    event_id = event.json()["id"]
    gallery = client.post(
        f"/events/{event_id}/galleries",
        json={"title": "Bad"},
        headers=_auth(token),
    )
    gallery_id = gallery.json()["id"]
    response = client.post(
        f"/galleries/{gallery_id}/photos",
        headers=_auth(token),
        files={"file": ("bad.txt", b"not-an-image", "text/plain")},
    )
    assert response.status_code == 400


def _wait_storage_gone(storage, *keys: str) -> None:
    for _ in range(5):
        if all(not storage.exists(key) for key in keys if key):
            return
        time.sleep(0.2)
    assert all(not storage.exists(key) for key in keys if key)


def test_event_status_follows_publish_and_archive() -> None:
    token = _register("Status Org")
    created = client.post("/events", json=_event_payload(), headers=_auth(token))
    assert created.status_code == 201, created.text
    event_id = created.json()["id"]
    assert created.json()["status"] == "draft"
    assert created.json()["is_public"] is False

    gallery = client.post(
        f"/events/{event_id}/galleries",
        json={"title": "Main", "is_public": True},
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text
    gallery_id = gallery.json()["id"]
    assert gallery.json()["event_is_public"] is True

    live = client.get(f"/events/{event_id}", headers=_auth(token))
    assert live.status_code == 200
    assert live.json()["status"] == "active"
    assert live.json()["is_public"] is True

    unpublished = client.patch(
        f"/events/{event_id}",
        json={"is_public": False},
        headers=_auth(token),
    )
    assert unpublished.status_code == 200
    assert unpublished.json()["status"] == "draft"
    assert unpublished.json()["is_public"] is False

    completed = client.patch(
        f"/events/{event_id}",
        json={"status": "completed", "is_public": True},
        headers=_auth(token),
    )
    assert completed.status_code == 200
    # Explicit completed wins; is_public can stay true for guest access after the event.
    assert completed.json()["status"] == "completed"
    assert completed.json()["is_public"] is True

    republish = client.patch(
        f"/events/{event_id}",
        json={"is_public": True},
        headers=_auth(token),
    )
    assert republish.status_code == 200
    assert republish.json()["status"] == "active"

    archived = client.patch(
        f"/events/{event_id}",
        json={"status": "archived"},
        headers=_auth(token),
    )
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"
    assert archived.json()["is_public"] is False

    gallery_after = client.get(f"/galleries/{gallery_id}", headers=_auth(token))
    assert gallery_after.status_code == 200
    assert gallery_after.json()["is_public"] is False
    assert gallery_after.json()["guest_access_ready"] is False

    token = _register("Gallery Delete Org")
    event = client.post("/events", json=_event_payload(), headers=_auth(token))
    assert event.status_code == 201, event.text
    event_id = event.json()["id"]

    gallery = client.post(
        f"/events/{event_id}/galleries",
        json={"title": "To Delete"},
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text
    gallery_id = gallery.json()["id"]

    upload = client.post(
        f"/galleries/{gallery_id}/photos",
        headers=_auth(token),
        files={"file": ("shot.jpg", _jpeg_bytes(), "image/jpeg")},
    )
    assert upload.status_code == 201, upload.text
    photo_id = upload.json()["id"]
    processed = process_photo(uuid.UUID(photo_id))
    assert processed.status.value == "ready"

    storage = get_storage()
    keys = [processed.storage_key, processed.thumbnail_key, processed.web_key]
    assert storage.exists(processed.storage_key)

    deleted = client.delete(f"/galleries/{gallery_id}", headers=_auth(token))
    assert deleted.status_code == 204
    assert client.get(f"/galleries/{gallery_id}", headers=_auth(token)).status_code == 404
    _wait_storage_gone(storage, *keys)


def test_event_delete_purges_nested_storage() -> None:
    token = _register("Event Delete Org")
    event = client.post("/events", json=_event_payload(), headers=_auth(token))
    assert event.status_code == 201, event.text
    event_id = event.json()["id"]

    gallery = client.post(
        f"/events/{event_id}/galleries",
        json={"title": "Nested"},
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text
    gallery_id = gallery.json()["id"]

    upload = client.post(
        f"/galleries/{gallery_id}/photos",
        headers=_auth(token),
        files={"file": ("nested.jpg", _jpeg_bytes((10, 80, 160)), "image/jpeg")},
    )
    assert upload.status_code == 201, upload.text
    photo_id = upload.json()["id"]
    processed = process_photo(uuid.UUID(photo_id))
    assert processed.status.value == "ready"

    storage = get_storage()
    keys = [processed.storage_key, processed.thumbnail_key, processed.web_key]

    deleted = client.delete(f"/events/{event_id}", headers=_auth(token))
    assert deleted.status_code == 204
    assert client.get(f"/events/{event_id}", headers=_auth(token)).status_code == 404
    assert client.get(f"/galleries/{gallery_id}", headers=_auth(token)).status_code == 404
    _wait_storage_gone(storage, *keys)
