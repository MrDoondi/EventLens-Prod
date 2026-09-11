from __future__ import annotations

import json
import logging
import os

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
os.environ.setdefault("CORS_ORIGINS", "http://localhost:3000")
os.environ.setdefault("LOG_JSON", "true")

from app.core.config import clear_settings_cache
from app.core.logging import JsonLogFormatter, configure_logging
from app.face.warmup import warm_face_embedder
from app.providers.factory import clear_provider_caches

clear_settings_cache()
clear_provider_caches()

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_cors_allows_configured_origin() -> None:
    response = client.options(
        "/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code in {200, 204}
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_request_id_header_echo() -> None:
    response = client.get("/health", headers={"X-Request-ID": "phase5-test-id"})
    assert response.status_code == 200
    assert response.headers.get("x-request-id") == "phase5-test-id"


def test_json_log_formatter_includes_request_fields() -> None:
    formatter = JsonLogFormatter()
    record = logging.LogRecord(
        name="eventlens.request",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="request",
        args=(),
        exc_info=None,
    )
    record.request_id = "abc"
    record.method = "GET"
    record.path = "/health"
    record.status_code = 200
    record.duration_ms = 1.23
    payload = json.loads(formatter.format(record))
    assert payload["request_id"] == "abc"
    assert payload["method"] == "GET"
    assert payload["path"] == "/health"
    assert payload["status_code"] == 200


def test_warm_face_embedder_noop_for_off_provider() -> None:
    assert warm_face_embedder(force=True) is True


def test_meta_face_includes_engine_warmed() -> None:
    response = client.get("/meta/face")
    assert response.status_code == 200
    body = response.json()
    assert "engine_warmed" in body
    assert "provider_ok" in body


def test_configure_logging_json() -> None:
    configure_logging(json_logs=True)
    root = logging.getLogger()
    assert root.handlers
    assert isinstance(root.handlers[0].formatter, JsonLogFormatter)
