from __future__ import annotations

import io
import os
import uuid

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

from app.core.config import clear_settings_cache
from app.providers.factory import clear_provider_caches

clear_settings_cache()
clear_provider_caches()

from app.main import app

client = TestClient(app)


def _unique_email() -> str:
    return f"brand-{uuid.uuid4().hex[:10]}@example.com"


def _register() -> str:
    response = client.post(
        "/auth/register",
        json={
            "organization_name": "Brand Studio",
            "full_name": "Owner",
            "email": _unique_email(),
            "password": "SecurePass123!",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _png_bytes() -> bytes:
    image = Image.new("RGB", (120, 120), (196, 165, 116))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_organization_logo_upload_and_public_branding() -> None:
    token = _register()
    me = client.get("/auth/me", headers=_auth(token))
    assert me.status_code == 200
    assert me.json()["organization"]["logo_url"] is None
    assert me.json()["organization"]["name"] == "Brand Studio"

    upload = client.post(
        "/organizations/me/logo",
        headers=_auth(token),
        files={"file": ("logo.png", _png_bytes(), "image/png")},
    )
    assert upload.status_code == 200, upload.text
    logo_url = upload.json()["logo_url"]
    assert logo_url
    assert "http" in logo_url

    me2 = client.get("/auth/me", headers=_auth(token))
    assert me2.status_code == 200
    assert me2.json()["organization"]["logo_url"]

    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)
    event = client.post(
        "/events",
        json={
            "title": "Brand Event",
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
        json={"title": "Brand Gallery", "is_public": True, "require_guest_otp": False},
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text
    assert gallery.json()["organization_name"] == "Brand Studio"
    assert gallery.json()["organization_logo_url"]

    public = client.get(f"/public/galleries/{gallery.json()['id']}")
    assert public.status_code == 200
    body = public.json()
    assert body["organization_name"] == "Brand Studio"
    assert body["organization_logo_url"]

    removed = client.delete("/organizations/me/logo", headers=_auth(token))
    assert removed.status_code == 200
    assert removed.json()["logo_url"] is None

    public2 = client.get(f"/public/galleries/{gallery.json()['id']}")
    assert public2.status_code == 200
    assert public2.json()["organization_name"] == "Brand Studio"
    assert public2.json()["organization_logo_url"] is None
