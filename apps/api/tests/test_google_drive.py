from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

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
os.environ["GOOGLE_OAUTH_CLIENT_ID"] = "test-client-id.apps.googleusercontent.com"
os.environ["GOOGLE_OAUTH_CLIENT_SECRET"] = "test-client-secret"
os.environ["GOOGLE_OAUTH_REDIRECT_URI"] = (
    "http://localhost:3000/api/integrations/google/callback"
)

from app.core.config import clear_settings_cache
from app.providers.factory import clear_provider_caches

clear_settings_cache()
clear_provider_caches()

from fastapi.testclient import TestClient

from app.integrations.crypto import decrypt_secret, encrypt_secret
from app.integrations.google_drive import GoogleTokens
from app.main import app

client = TestClient(app)


def _unique_email() -> str:
    return f"drive-{uuid.uuid4().hex[:10]}@example.com"


def _register() -> str:
    response = client.post(
        "/auth/register",
        json={
            "organization_name": "Drive Org",
            "full_name": "Owner",
            "email": _unique_email(),
            "password": "SecurePass123!",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _gallery(token: str) -> str:
    now = datetime.now(timezone.utc)
    suffix = uuid.uuid4().hex[:8]
    event = client.post(
        "/events",
        json={
            "title": f"Drive Event {suffix}",
            "event_type": "wedding",
            "start_date": now.isoformat(),
            "end_date": (now + timedelta(days=1)).isoformat(),
            "is_public": False,
        },
        headers=_auth(token),
    )
    assert event.status_code == 201, event.text
    gallery = client.post(
        f"/events/{event.json()['id']}/galleries",
        json={"title": f"Drive Gallery {suffix}", "is_public": False},
        headers=_auth(token),
    )
    assert gallery.status_code == 201, gallery.text
    return gallery.json()["id"]


def test_encrypt_roundtrip() -> None:
    token = encrypt_secret("refresh-token-value")
    assert decrypt_secret(token) == "refresh-token-value"


def test_google_status_not_connected() -> None:
    token = _register()
    response = client.get("/integrations/google/status", headers=_auth(token))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["configured"] is True
    assert body["connected"] is False


def test_google_authorize_returns_url() -> None:
    token = _register()
    response = client.post(
        "/integrations/google/authorize",
        headers=_auth(token),
        json={"return_to": "/dashboard/settings"},
    )
    assert response.status_code == 200, response.text
    url = response.json()["authorize_url"]
    assert "accounts.google.com" in url
    assert "client_id=test-client-id" in url
    assert "state=" in url


def test_google_callback_stores_refresh_token() -> None:
    token = _register()
    start = client.post(
        "/integrations/google/authorize",
        headers=_auth(token),
        json={"return_to": "/dashboard/galleries/abc"},
    )
    assert start.status_code == 200
    # Pull state from authorize URL
    from urllib.parse import parse_qs, urlparse

    state = parse_qs(urlparse(start.json()["authorize_url"]).query)["state"][0]

    with patch("app.integrations.service.exchange_code") as exchange, patch(
        "app.integrations.service.fetch_user_email",
        return_value="photog@example.com",
    ):
        exchange.return_value = GoogleTokens(
            access_token="access",
            refresh_token="refresh-xyz",
            expires_in=3600,
        )
        done = client.post(
            "/integrations/google/callback",
            json={"code": "auth-code", "state": state},
        )
    assert done.status_code == 200, done.text
    body = done.json()
    assert body["email"] == "photog@example.com"
    assert "redirect_url" in body

    status = client.get("/integrations/google/status", headers=_auth(token))
    assert status.status_code == 200
    assert status.json()["connected"] is True
    assert status.json()["email"] == "photog@example.com"


def test_import_requires_connection() -> None:
    token = _register()
    gallery_id = _gallery(token)
    response = client.post(
        f"/integrations/google/galleries/{gallery_id}/import",
        headers=_auth(token),
        json={"folder_id": "folder123"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "google_not_connected"
    assert "Settings" in response.json()["error"]["message"]


def test_google_disconnect_clears_connection() -> None:
    token = _register()
    start = client.post(
        "/integrations/google/authorize",
        headers=_auth(token),
        json={"return_to": "/dashboard/settings"},
    )
    from urllib.parse import parse_qs, urlparse

    state = parse_qs(urlparse(start.json()["authorize_url"]).query)["state"][0]
    with patch("app.integrations.service.exchange_code") as exchange, patch(
        "app.integrations.service.fetch_user_email",
        return_value="drive@example.com",
    ):
        exchange.return_value = GoogleTokens(
            access_token="access",
            refresh_token="refresh-xyz",
            expires_in=3600,
        )
        done = client.post(
            "/integrations/google/callback",
            json={"code": "auth-code", "state": state},
        )
    assert done.status_code == 200, done.text
    assert client.get("/integrations/google/status", headers=_auth(token)).json()[
        "connected"
    ]

    deleted = client.delete("/integrations/google/connection", headers=_auth(token))
    assert deleted.status_code == 204
    status = client.get("/integrations/google/status", headers=_auth(token))
    assert status.status_code == 200
    assert status.json()["connected"] is False
    assert status.json()["email"] is None

    token = _register()
    gallery_id = _gallery(token)
    start = client.post(
        "/integrations/google/authorize",
        headers=_auth(token),
        json={"return_to": "/dashboard"},
    )
    from urllib.parse import parse_qs, urlparse

    state = parse_qs(urlparse(start.json()["authorize_url"]).query)["state"][0]
    with patch("app.integrations.service.exchange_code") as exchange, patch(
        "app.integrations.service.fetch_user_email",
        return_value="a@b.com",
    ):
        exchange.return_value = GoogleTokens(
            access_token="access",
            refresh_token="refresh-xyz",
        )
        client.post(
            "/integrations/google/callback",
            json={"code": "c", "state": state},
        )

    with patch("app.integrations.api.enqueue_google_drive_import") as enqueue:
        response = client.post(
            f"/integrations/google/galleries/{gallery_id}/import",
            headers=_auth(token),
            json={"folder_id": "folder123", "folder_name": "Ceremony"},
        )
    assert response.status_code == 200, response.text
    assert response.json()["queued"] is True
    enqueue.assert_called_once()
    kwargs = enqueue.call_args.kwargs
    assert kwargs["folder_id"] == "folder123"
    assert str(kwargs["gallery_id"]) == gallery_id
