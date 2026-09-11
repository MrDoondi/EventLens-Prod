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
os.environ.setdefault("FACE_DETECTION_PROVIDER", "hash")
os.environ.setdefault("FACE_WARMUP_ON_STARTUP", "false")

from app.core.config import clear_settings_cache
from app.core.quotas import quotas_for
from app.core.enums import SubscriptionPlan
from app.providers.factory import clear_provider_caches

clear_settings_cache()
clear_provider_caches()

from app.main import app

client = TestClient(app)


def _unique_email() -> str:
    return f"quota-{uuid.uuid4().hex[:10]}@example.com"


def _register() -> str:
    response = client.post(
        "/auth/register",
        json={
            "organization_name": "Quota Studio",
            "full_name": "Owner",
            "email": _unique_email(),
            "password": "SecurePass123!",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _jpeg_bytes() -> bytes:
    image = Image.new("RGB", (64, 64), (40, 120, 200))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


def test_organization_usage_on_me_and_org_endpoints() -> None:
    token = _register()
    limits = quotas_for(SubscriptionPlan.FREE)

    me = client.get("/auth/me", headers=_auth(token))
    assert me.status_code == 200, me.text
    org = me.json()["organization"]
    assert org["subscription_plan"] == "free"
    assert org["photos_used"] == 0
    assert org["storage_bytes_used"] == 0
    assert org["photos_limit"] == limits.max_photos
    assert org["storage_bytes_limit"] == limits.max_storage_bytes

    now = datetime.now(timezone.utc)
    event = client.post(
        "/events",
        json={
            "title": "Quota Event",
            "event_type": "other",
            "start_date": now.isoformat(),
            "end_date": (now + timedelta(days=1)).isoformat(),
            "is_public": False,
        },
        headers=_auth(token),
    )
    assert event.status_code == 201, event.text
    gallery = client.post(
        f"/events/{event.json()['id']}/galleries",
        json={"title": "Album"},
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text

    data = _jpeg_bytes()
    upload = client.post(
        f"/galleries/{gallery.json()['id']}/photos",
        headers=_auth(token),
        files={"file": ("shot.jpg", data, "image/jpeg")},
    )
    assert upload.status_code == 201, upload.text

    org_me = client.get("/organizations/me", headers=_auth(token))
    assert org_me.status_code == 200, org_me.text
    body = org_me.json()
    assert body["photos_used"] == 1
    assert body["storage_bytes_used"] == len(data)
    assert body["photos_limit"] == limits.max_photos
    assert body["storage_bytes_limit"] == limits.max_storage_bytes
