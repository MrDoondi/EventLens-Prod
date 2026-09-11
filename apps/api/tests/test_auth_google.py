from __future__ import annotations

import os
import uuid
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
os.environ["GOOGLE_AUTH_REDIRECT_URI"] = (
    "http://localhost:3000/api/auth/google/callback"
)

from app.core.config import clear_settings_cache
from app.providers.factory import clear_provider_caches

clear_settings_cache()
clear_provider_caches()

from fastapi.testclient import TestClient

from app.auth.google_oauth import GoogleAuthProfile
from app.main import app

client = TestClient(app)


def _unique_email() -> str:
    return f"gauth-{uuid.uuid4().hex[:10]}@example.com"


def test_google_auth_status_configured() -> None:
    response = client.get("/auth/google/status")
    assert response.status_code == 200
    assert response.json()["configured"] is True


def test_google_auth_start_returns_authorize_url() -> None:
    response = client.post("/auth/google/start", json={"return_to": "/dashboard"})
    assert response.status_code == 200, response.text
    url = response.json()["authorize_url"]
    assert "accounts.google.com" in url
    assert "openid" in url
    assert "drive.readonly" not in url
    assert "api%2Fauth%2Fgoogle%2Fcallback" in url or "/api/auth/google/callback" in url


def test_google_new_user_needs_studio_then_complete_free() -> None:
    email = _unique_email()
    sub = f"google-sub-{uuid.uuid4().hex[:12]}"

    start = client.post("/auth/google/start", json={"return_to": "/dashboard"})
    assert start.status_code == 200
    # Extract state from authorize URL
    from urllib.parse import parse_qs, urlparse

    query = parse_qs(urlparse(start.json()["authorize_url"]).query)
    state = query["state"][0]

    with (
        patch(
            "app.auth.service.exchange_auth_code",
            return_value="access-token",
        ),
        patch(
            "app.auth.service.fetch_auth_profile",
            return_value=GoogleAuthProfile(
                sub=sub,
                email=email,
                full_name="New Photographer",
                email_verified=True,
            ),
        ),
    ):
        callback = client.post(
            "/auth/google/callback",
            json={"code": "fake-code", "state": state},
        )
    assert callback.status_code == 200, callback.text
    body = callback.json()
    assert body["status"] == "needs_studio"
    pending = body["pending_token"]

    complete = client.post(
        "/auth/google/complete",
        json={"pending_token": pending, "organization_name": "Google Studio"},
    )
    assert complete.status_code == 201, complete.text
    data = complete.json()
    assert data["organization"]["subscription_plan"] == "free"
    assert data["account"]["email"] == email
    assert data["account"]["is_verified"] is True
    assert data["access_token"]

    # Pending token single-use
    reuse = client.post(
        "/auth/google/complete",
        json={"pending_token": pending, "organization_name": "Other"},
    )
    assert reuse.status_code == 401

    # Password login fails for Google-only account
    login = client.post(
        "/auth/login",
        json={"email": email, "password": "anything-here"},
    )
    assert login.status_code == 401


def test_google_existing_sub_logs_in() -> None:
    email = _unique_email()
    sub = f"google-sub-{uuid.uuid4().hex[:12]}"
    from urllib.parse import parse_qs, urlparse

    start = client.post("/auth/google/start", json={})
    state = parse_qs(urlparse(start.json()["authorize_url"]).query)["state"][0]

    with (
        patch("app.auth.service.exchange_auth_code", return_value="tok"),
        patch(
            "app.auth.service.fetch_auth_profile",
            return_value=GoogleAuthProfile(
                sub=sub, email=email, full_name="First", email_verified=True
            ),
        ),
    ):
        first = client.post("/auth/google/callback", json={"code": "c1", "state": state})
    pending = first.json()["pending_token"]
    created = client.post(
        "/auth/google/complete",
        json={"pending_token": pending, "organization_name": "Repeat Studio"},
    )
    assert created.status_code == 201

    start2 = client.post("/auth/google/start", json={})
    state2 = parse_qs(urlparse(start2.json()["authorize_url"]).query)["state"][0]
    with (
        patch("app.auth.service.exchange_auth_code", return_value="tok2"),
        patch(
            "app.auth.service.fetch_auth_profile",
            return_value=GoogleAuthProfile(
                sub=sub, email=email, full_name="First", email_verified=True
            ),
        ),
    ):
        again = client.post("/auth/google/callback", json={"code": "c2", "state": state2})
    assert again.status_code == 200, again.text
    assert "access_token" in again.json()
    assert again.json()["account"]["email"] == email


def test_google_links_existing_email_password_account() -> None:
    email = _unique_email()
    password = "SecurePass123!"
    register = client.post(
        "/auth/register",
        json={
            "organization_name": "Link Studio",
            "full_name": "Owner",
            "email": email,
            "password": password,
        },
    )
    assert register.status_code == 201
    assert register.json()["account"]["is_verified"] is False

    from urllib.parse import parse_qs, urlparse

    start = client.post("/auth/google/start", json={})
    state = parse_qs(urlparse(start.json()["authorize_url"]).query)["state"][0]
    sub = f"google-sub-{uuid.uuid4().hex[:12]}"

    with (
        patch("app.auth.service.exchange_auth_code", return_value="tok"),
        patch(
            "app.auth.service.fetch_auth_profile",
            return_value=GoogleAuthProfile(
                sub=sub, email=email, full_name="Owner", email_verified=True
            ),
        ),
    ):
        linked = client.post("/auth/google/callback", json={"code": "c", "state": state})
    assert linked.status_code == 200, linked.text
    assert "access_token" in linked.json()
    assert linked.json()["account"]["is_verified"] is True

    # Password still works after link
    login = client.post("/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200
