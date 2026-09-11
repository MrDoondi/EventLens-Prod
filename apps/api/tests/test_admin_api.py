from __future__ import annotations

import os
import uuid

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
os.environ.setdefault("FACE_DETECTION_PROVIDER", "off")
os.environ.setdefault("FACE_WARMUP_ON_STARTUP", "false")
os.environ["ADMIN_USERNAME"] = "eventlens-admin"
os.environ["ADMIN_PASSWORD"] = "test-admin-pass-12"

from app.core.config import clear_settings_cache
from app.providers.factory import clear_provider_caches

clear_settings_cache()
clear_provider_caches()

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _unique_email() -> str:
    return f"admin-{uuid.uuid4().hex[:10]}@example.com"


def _register() -> tuple[str, str]:
    email = _unique_email()
    response = client.post(
        "/auth/register",
        json={
            "organization_name": "Admin Target Studio",
            "full_name": "Owner",
            "email": email,
            "password": "SecurePass123!",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    return body["access_token"], body["organization"]["id"]


def _admin_token() -> str:
    response = client.post(
        "/internal/admin/login",
        json={"username": "eventlens-admin", "password": "test-admin-pass-12"},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def test_register_defaults_to_free_plan() -> None:
    token, _org_id = _register()
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    org = me.json()["organization"]
    assert org["subscription_plan"] == "free"
    assert org["photos_limit"] == 500


def test_admin_login_rejects_bad_password() -> None:
    response = client.post(
        "/internal/admin/login",
        json={"username": "eventlens-admin", "password": "wrong-password"},
    )
    assert response.status_code == 401


def test_admin_list_requires_admin_token() -> None:
    missing = client.get("/internal/admin/organizations")
    assert missing.status_code == 401

    studio_token, _org_id = _register()
    as_studio = client.get(
        "/internal/admin/organizations",
        headers={"Authorization": f"Bearer {studio_token}"},
    )
    assert as_studio.status_code == 404


def test_admin_lists_and_patches_plan() -> None:
    _studio_token, org_id = _register()
    admin = _admin_token()
    headers = {"Authorization": f"Bearer {admin}"}

    listed = client.get("/internal/admin/organizations", headers=headers)
    assert listed.status_code == 200, listed.text
    ids = {row["id"] for row in listed.json()}
    assert org_id in ids

    detail = client.get(f"/internal/admin/organizations/{org_id}", headers=headers)
    assert detail.status_code == 200, detail.text
    assert detail.json()["subscription_plan"] == "free"

    patched = client.patch(
        f"/internal/admin/organizations/{org_id}",
        headers=headers,
        json={"subscription_plan": "starter", "is_active": False},
    )
    assert patched.status_code == 200, patched.text
    body = patched.json()
    assert body["subscription_plan"] == "starter"
    assert body["is_active"] is False
    assert body["photos_limit"] == 5000


def test_admin_delete_organization_requires_confirm_name() -> None:
    email = _unique_email()
    created = client.post(
        "/auth/register",
        json={
            "organization_name": "Doomed Studio",
            "full_name": "Owner",
            "email": email,
            "password": "SecurePass123!",
        },
    )
    assert created.status_code == 201, created.text
    org_id = created.json()["organization"]["id"]
    headers = {"Authorization": f"Bearer {_admin_token()}"}

    wrong = client.request(
        "DELETE",
        f"/internal/admin/organizations/{org_id}",
        headers=headers,
        json={"confirm_name": "Wrong Name"},
    )
    assert wrong.status_code == 400
    assert wrong.json()["error"]["code"] == "confirm_mismatch"

    deleted = client.request(
        "DELETE",
        f"/internal/admin/organizations/{org_id}",
        headers=headers,
        json={"confirm_name": "Doomed Studio"},
    )
    assert deleted.status_code == 204, deleted.text

    missing = client.get(f"/internal/admin/organizations/{org_id}", headers=headers)
    assert missing.status_code == 404

    after = client.post(
        "/auth/login",
        json={"email": email, "password": "SecurePass123!"},
    )
    assert after.status_code == 401
