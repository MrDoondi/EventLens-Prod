from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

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

from app.core.config import clear_settings_cache
from app.providers.factory import clear_provider_caches

clear_settings_cache()
clear_provider_caches()

from app.main import app

client = TestClient(app)


def _unique_email() -> str:
    return f"exp-{uuid.uuid4().hex[:10]}@example.com"


def _register() -> str:
    response = client.post(
        "/auth/register",
        json={
            "organization_name": "Expiry Org",
            "full_name": "Owner",
            "email": _unique_email(),
            "password": "SecurePass123!",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _public_gallery(token: str) -> str:
    now = datetime.now(timezone.utc)
    event = client.post(
        "/events",
        json={
            "title": "Expiry Wedding",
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
        json={"title": "Expiry Gallery", "is_public": True},
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text
    assert gallery.json().get("guest_expires_at") is None
    return gallery.json()["id"]


def test_guest_expires_at_null_by_default_and_public_ok() -> None:
    token = _register()
    gallery_id = _public_gallery(token)
    meta = client.get(f"/public/galleries/{gallery_id}")
    assert meta.status_code == 200, meta.text
    assert meta.json()["guest_expires_at"] is None


def test_public_gallery_404_after_expiry() -> None:
    token = _register()
    gallery_id = _public_gallery(token)
    past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
    updated = client.patch(
        f"/galleries/{gallery_id}",
        json={"guest_expires_at": past},
        headers=_auth(token),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["guest_expires_at"] is not None

    # Studio still sees the gallery.
    studio = client.get(f"/galleries/{gallery_id}", headers=_auth(token))
    assert studio.status_code == 200, studio.text

    public = client.get(f"/public/galleries/{gallery_id}")
    assert public.status_code == 404
    assert public.json()["error"]["code"] == "not_found"


def test_clear_guest_expires_reopens_public() -> None:
    token = _register()
    gallery_id = _public_gallery(token)
    past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    client.patch(
        f"/galleries/{gallery_id}",
        json={"guest_expires_at": past},
        headers=_auth(token),
    )
    assert client.get(f"/public/galleries/{gallery_id}").status_code == 404

    cleared = client.patch(
        f"/galleries/{gallery_id}",
        json={"guest_expires_at": None},
        headers=_auth(token),
    )
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["guest_expires_at"] is None
    assert client.get(f"/public/galleries/{gallery_id}").status_code == 200


def test_future_expiry_keeps_public_open() -> None:
    token = _register()
    gallery_id = _public_gallery(token)
    future = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    updated = client.patch(
        f"/galleries/{gallery_id}",
        json={"guest_expires_at": future},
        headers=_auth(token),
    )
    assert updated.status_code == 200, updated.text
    public = client.get(f"/public/galleries/{gallery_id}")
    assert public.status_code == 200, public.text
    assert public.json()["guest_expires_at"] is not None
