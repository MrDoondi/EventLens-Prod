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

from app.core.config import clear_settings_cache
from app.providers.factory import clear_provider_caches

clear_settings_cache()
clear_provider_caches()

from app.face.indexing import index_photo_faces
from app.main import app
from app.photo.processing import process_photo
from app.providers.face_null import NullFaceEmbedder
from app.providers.factory import get_face_embedder

# Isolate from Celery worker (InsightFace) races during hash-provider tests.
import app.face.queue as face_queue
import app.photo.processing as photo_processing
import app.photo.queue as photo_queue
import app.photo.service as photo_service

face_queue.enqueue_index_faces = lambda _photo_id: None  # type: ignore[assignment]
photo_processing.enqueue_index_faces = face_queue.enqueue_index_faces  # type: ignore[assignment]
photo_queue.enqueue_process_photo = lambda _photo_id, **_kwargs: None  # type: ignore[assignment]
photo_service.enqueue_process_photo = photo_queue.enqueue_process_photo  # type: ignore[assignment]

client = TestClient(app)


def _unique_email() -> str:
    return f"phase4-{uuid.uuid4().hex[:10]}@example.com"


def _register() -> str:
    response = client.post(
        "/auth/register",
        json={
            "organization_name": "Phase4 Org",
            "full_name": "Owner",
            "email": _unique_email(),
            "password": "SecurePass123!",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _jpeg_bytes(color: tuple[int, int, int] = (12, 80, 160)) -> bytes:
    image = Image.new("RGB", (240, 180), color=color)
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=90)
    return buffer.getvalue()


def _setup_public_gallery(token: str) -> tuple[str, str, bytes]:
    now = datetime.now(timezone.utc)
    event = client.post(
        "/events",
        json={
            "title": "Public Wedding",
            "event_type": "wedding",
            "start_date": now.isoformat(),
            "end_date": (now + timedelta(days=1)).isoformat(),
            "is_public": True,
        },
        headers=_auth(token),
    )
    assert event.status_code == 201, event.text
    event_id = event.json()["id"]

    gallery = client.post(
        f"/events/{event_id}/galleries",
        json={"title": "Ceremony", "is_public": True, "require_guest_otp": False},
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text
    gallery_id = gallery.json()["id"]
    image = _jpeg_bytes()
    upload = client.post(
        f"/galleries/{gallery_id}/photos",
        headers=_auth(token),
        files={"file": ("guest.jpg", image, "image/jpeg")},
    )
    assert upload.status_code == 201, upload.text
    photo_id = upload.json()["id"]
    process_photo(uuid.UUID(photo_id))
    # Sync index after processing; re-run in case the worker raced with a null/hash job.
    count = index_photo_faces(uuid.UUID(photo_id))
    assert count == 1
    return event_id, gallery_id, image, photo_id


def test_null_embedder_for_ci() -> None:
    embedder = NullFaceEmbedder()
    assert embedder.detect_and_embed.__name__ == "detect_and_embed"
    assert get_face_embedder().__class__.__name__ == "HashFaceEmbedder"


def test_public_requires_is_public_flags() -> None:
    token = _register()
    now = datetime.now(timezone.utc)
    private = client.post(
        "/events",
        json={
            "title": "Private",
            "event_type": "other",
            "start_date": now.isoformat(),
            "end_date": (now + timedelta(days=1)).isoformat(),
            "is_public": False,
        },
        headers=_auth(token),
    )
    event_id = private.json()["id"]
    gallery = client.post(
        f"/events/{event_id}/galleries",
        json={"title": "Hidden", "is_public": False},
        headers=_auth(token),
    )
    gallery_id = gallery.json()["id"]

    assert client.get(f"/public/events/{event_id}").status_code == 404
    assert client.get(f"/public/galleries/{gallery_id}").status_code == 404
    find = client.post(
        f"/public/galleries/{gallery_id}/find-me",
        files={"file": ("s.jpg", _jpeg_bytes(), "image/jpeg")},
    )
    assert find.status_code == 404


def test_publishing_gallery_also_publishes_event() -> None:
    token = _register()
    now = datetime.now(timezone.utc)
    created = client.post(
        "/events",
        json={
            "title": "Needs Publish",
            "event_type": "other",
            "start_date": now.isoformat(),
            "end_date": (now + timedelta(days=1)).isoformat(),
            "is_public": False,
        },
        headers=_auth(token),
    )
    assert created.status_code == 201, created.text
    event_id = created.json()["id"]
    gallery = client.post(
        f"/events/{event_id}/galleries",
        json={"title": "Party", "is_public": False},
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text
    gallery_id = gallery.json()["id"]
    assert gallery.json()["guest_access_ready"] is False

    # Gallery-only public is not enough for guests.
    half = client.patch(
        f"/galleries/{gallery_id}",
        json={"is_public": True},
        headers=_auth(token),
    )
    assert half.status_code == 200, half.text
    body = half.json()
    assert body["is_public"] is True
    assert body["event_is_public"] is True
    assert body["guest_access_ready"] is True

    event = client.get(f"/events/{event_id}", headers=_auth(token))
    assert event.status_code == 200
    assert event.json()["status"] == "active"
    assert event.json()["is_public"] is True

    event = client.get(f"/events/{event_id}", headers=_auth(token))
    assert event.status_code == 200
    assert event.json()["is_public"] is True
    assert client.get(f"/public/galleries/{gallery_id}").status_code == 200


def test_upload_index_find_me_e2e() -> None:
    token = _register()
    event_id, gallery_id, image, photo_id = _setup_public_gallery(token)
    # Ensure vectors are present even if Celery re-indexed concurrently.
    assert index_photo_faces(uuid.UUID(photo_id)) == 1

    public_event = client.get(f"/public/events/{event_id}")
    assert public_event.status_code == 200
    public_gallery = client.get(f"/public/galleries/{gallery_id}")
    assert public_gallery.status_code == 200
    assert public_gallery.json()["title"] == "Ceremony"

    find = client.post(
        f"/public/galleries/{gallery_id}/find-me",
        files={"file": ("selfie.jpg", image, "image/jpeg")},
    )
    assert find.status_code == 200, find.text
    body = find.json()
    assert len(body["photos"]) >= 1
    assert len(body["matches"]) >= 1
    assert body["matches"][0]["score"] >= 0.9
    assert "face_index" in body["matches"][0]

    listed = client.get(f"/galleries/{gallery_id}/photos", headers=_auth(token))
    assert listed.status_code == 200
    assert listed.json()[0]["face_count"] == 1
    assert body["photos"][0]["id"] == listed.json()[0]["id"]
    # Public find-me hydrates from DB; face_count should match photographer view.
    assert body["photos"][0].get("face_count") == listed.json()[0]["face_count"]

    gallery = client.get(f"/galleries/{gallery_id}", headers=_auth(token))
    assert gallery.status_code == 200
    assert gallery.json()["photos_indexed"] >= 1
    assert gallery.json()["faces_total"] >= 1


def test_find_me_no_face_with_null_provider(monkeypatch) -> None:
    token = _register()
    _, gallery_id, _, _ = _setup_public_gallery(token)

    from app.public import service as public_service

    original = public_service.get_face_embedder
    monkeypatch.setattr(public_service, "get_face_embedder", lambda: NullFaceEmbedder())
    try:
        response = client.post(
            f"/public/galleries/{gallery_id}/find-me",
            files={"file": ("s.jpg", _jpeg_bytes((1, 2, 3)), "image/jpeg")},
        )
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "face_not_detected"
    finally:
        monkeypatch.setattr(public_service, "get_face_embedder", original)
