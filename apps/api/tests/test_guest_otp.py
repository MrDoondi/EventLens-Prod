from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone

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
from app.public.otp_store import normalize_phone_e164

clear_settings_cache()
clear_provider_caches()
MemorySmsBackend.last_code = None
MemorySmsBackend.last_phone = None

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _unique_email() -> str:
    return f"otp-{uuid.uuid4().hex[:10]}@example.com"


def _register() -> str:
    response = client.post(
        "/auth/register",
        json={
            "organization_name": "OTP Org",
            "full_name": "Owner",
            "email": _unique_email(),
            "password": "SecurePass123!",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _public_gallery(token: str, *, require_otp: bool = True) -> str:
    now = datetime.now(timezone.utc)
    event = client.post(
        "/events",
        json={
            "title": "OTP Wedding",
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
        json={
            "title": "OTP Gallery",
            "is_public": True,
            "require_guest_otp": require_otp,
        },
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text
    return gallery.json()["id"]


def test_normalize_phone_india() -> None:
    assert normalize_phone_e164("9876543210") == "+919876543210"
    assert normalize_phone_e164("+91 98765 43210") == "+919876543210"


def test_guest_otp_gates_find_me() -> None:
    token = _register()
    gallery_id = _public_gallery(token, require_otp=True)

    meta = client.get(f"/public/galleries/{gallery_id}")
    assert meta.status_code == 200
    body = meta.json()
    assert body["require_guest_otp"] is True
    assert body["guest_unlocked"] is False

    blocked = client.post(
        f"/public/galleries/{gallery_id}/find-me",
        files={"file": ("x.jpg", b"not-an-image", "image/jpeg")},
    )
    assert blocked.status_code == 401
    assert blocked.json()["error"]["code"] == "guest_otp_required"

    MemorySmsBackend.last_code = None
    request = client.post(
        f"/public/galleries/{gallery_id}/otp/request",
        json={"phone": "9876543210", "notify_opt_in": True},
    )
    assert request.status_code == 200, request.text
    assert request.json()["phone_e164"] == "+919876543210"
    assert "code" not in request.json()
    assert MemorySmsBackend.last_code is not None
    code = MemorySmsBackend.last_code

    bad = client.post(
        f"/public/galleries/{gallery_id}/otp/verify",
        json={"phone": "9876543210", "code": "000000"},
    )
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "invalid_otp"

    verify = client.post(
        f"/public/galleries/{gallery_id}/otp/verify",
        json={"phone": "9876543210", "code": code},
    )
    assert verify.status_code == 200, verify.text
    session = verify.json()["guest_session_token"]
    assert session
    assert "code" not in verify.json()

    unlocked = client.get(
        f"/public/galleries/{gallery_id}",
        headers={"X-Guest-Session": session},
    )
    assert unlocked.status_code == 200
    assert unlocked.json()["guest_unlocked"] is True


def test_new_gallery_defaults_otp_off() -> None:
    token = _register()
    now = datetime.now(timezone.utc)
    event = client.post(
        "/events",
        json={
            "title": "Default OTP Event",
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
        json={"title": "Default OTP Gallery", "is_public": True},
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text
    assert gallery.json()["require_guest_otp"] is False
    meta = client.get(f"/public/galleries/{gallery.json()['id']}")
    assert meta.status_code == 200
    assert meta.json()["require_guest_otp"] is False
    assert meta.json()["guest_unlocked"] is True


def test_guest_otp_optional_gallery_skips_gate() -> None:
    token = _register()
    gallery_id = _public_gallery(token, require_otp=False)
    meta = client.get(f"/public/galleries/{gallery_id}")
    assert meta.status_code == 200
    assert meta.json()["require_guest_otp"] is False
    assert meta.json()["guest_unlocked"] is True
