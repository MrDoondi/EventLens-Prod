from __future__ import annotations

import os
import uuid

import pytest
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

from app.core.config import clear_settings_cache

clear_settings_cache()

from app.main import app

client = TestClient(app)


def _unique_email() -> str:
    return f"owner-{uuid.uuid4().hex[:10]}@example.com"


def test_register_login_me_refresh_logout() -> None:
    email = _unique_email()
    password = "SecurePass123!"

    register = client.post(
        "/auth/register",
        json={
            "organization_name": "Acme Photos",
            "full_name": "Alex Owner",
            "email": email,
            "password": password,
        },
    )
    assert register.status_code == 201, register.text
    body = register.json()
    assert body["account"]["role"] == "owner"
    assert body["organization"]["slug"].startswith("acme-photos")
    access = body["access_token"]
    refresh = body["refresh_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {access}"})
    assert me.status_code == 200
    assert me.json()["account"]["email"] == email

    login = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    refresh2 = login.json()["refresh_token"]

    refreshed = client.post("/auth/refresh", json={"refresh_token": refresh2})
    assert refreshed.status_code == 200
    new_refresh = refreshed.json()["refresh_token"]
    assert new_refresh != refresh2

    # Old refresh must be revoked after rotation
    stale = client.post("/auth/refresh", json={"refresh_token": refresh2})
    assert stale.status_code == 401

    logout = client.post("/auth/logout", json={"refresh_token": new_refresh})
    assert logout.status_code == 204

    after_logout = client.post("/auth/refresh", json={"refresh_token": new_refresh})
    assert after_logout.status_code == 401

    # First register refresh also still valid until used/revoked — revoke leftover
    client.post("/auth/logout", json={"refresh_token": refresh})


def test_bad_password() -> None:
    email = _unique_email()
    client.post(
        "/auth/register",
        json={
            "organization_name": "Bad Pass Co",
            "full_name": "User",
            "email": email,
            "password": "SecurePass123!",
        },
    )
    response = client.post(
        "/auth/login",
        json={"email": email, "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_duplicate_email_conflict() -> None:
    email = _unique_email()
    payload = {
        "organization_name": "Dup Org",
        "full_name": "User",
        "email": email,
        "password": "SecurePass123!",
    }
    assert client.post("/auth/register", json=payload).status_code == 201
    again = client.post("/auth/register", json=payload)
    assert again.status_code == 409


def test_me_requires_auth() -> None:
    response = client.get("/auth/me")
    assert response.status_code == 401
