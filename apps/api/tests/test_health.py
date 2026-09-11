from fastapi.testclient import TestClient

# Import after env is available in container; for local unit runs set minimal env.
os_environ_defaults = {
    "DATABASE_URL": "postgresql+psycopg://eventlens:eventlens@postgres:5432/eventlens",
    "REDIS_URL": "redis://redis:6379/0",
    "JWT_SECRET": "change-me-phase0-dev-secret-min-32-chars!!",
    "STORAGE_ACCESS_KEY": "minio",
    "STORAGE_SECRET_KEY": "minioadmin",
}

import os

for key, value in os_environ_defaults.items():
    os.environ.setdefault(key, value)

from app.core.config import clear_settings_cache

clear_settings_cache()

from app.main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_ready_has_checks() -> None:
    response = client.get("/ready")
    assert response.status_code in {200, 503}
    body = response.json()
    assert "checks" in body
    assert "database" in body["checks"]
    assert "redis" in body["checks"]
    assert "X-Request-ID" in response.headers
