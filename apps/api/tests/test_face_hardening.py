from __future__ import annotations

import os
from uuid import UUID, uuid4

import pytest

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
os.environ["FACE_DETECTION_PROVIDER"] = "hash"

from app.core.config import clear_settings_cache, get_settings
from app.face.quality import filter_quality_faces
from app.ports.face_embedder import DetectedFace
from app.ports.vector_store import FacePoint
from app.providers.factory import build_providers, clear_provider_caches
from app.providers.vector_qdrant import QdrantVectorStore

clear_settings_cache()
clear_provider_caches()


def test_default_match_threshold_is_production_grade() -> None:
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        DATABASE_URL="postgresql+psycopg://u:p@localhost:5432/db",
        JWT_SECRET="x" * 32,
        STORAGE_ACCESS_KEY="minio",
        STORAGE_SECRET_KEY="minioadmin",
    )
    assert settings.FACE_MATCH_SCORE_THRESHOLD == 0.45
    assert settings.FACE_MIN_DET_SCORE == 0.50
    assert settings.FACE_DET_SIZE == 640


def test_filter_quality_faces_drops_low_det_score(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FACE_MIN_DET_SCORE", "0.50")
    clear_settings_cache()
    faces = [
        DetectedFace(embedding=[0.1], det_score=0.2),
        DetectedFace(embedding=[0.2], det_score=0.5),
        DetectedFace(embedding=[0.3], det_score=0.9),
    ]
    kept = filter_quality_faces(faces)
    assert len(kept) == 2
    assert kept[0].det_score == 0.5
    assert kept[1].det_score == 0.9


def test_point_id_is_deterministic() -> None:
    photo_id = UUID("11111111-1111-1111-1111-111111111111")
    a = QdrantVectorStore.point_id(photo_id, 0)
    b = QdrantVectorStore.point_id(photo_id, 0)
    c = QdrantVectorStore.point_id(photo_id, 1)
    assert a == b
    assert a != c


def test_replace_photo_faces_payload_and_idempotent_ids() -> None:
    store = QdrantVectorStore(get_settings())
    store.ensure_collection()
    photo_id = uuid4()
    gallery_id = uuid4()
    org_id = uuid4()
    dim = get_settings().FACE_EMBEDDING_DIMENSION
    # Non-zero L2-normalized vector (cosine search rejects all-zero)
    embedding = [0.0] * dim
    embedding[0] = 1.0
    points = [
        FacePoint(
            photo_id=photo_id,
            gallery_id=gallery_id,
            org_id=org_id,
            embedding=embedding,
            face_index=0,
            det_score=0.91,
            bbox=(1.0, 2.0, 3.0, 4.0),
        )
    ]
    assert store.replace_photo_faces(photo_id, points) == 1
    assert store.replace_photo_faces(photo_id, points) == 1
    hits = store.search(
        gallery_id=gallery_id,
        embedding=embedding,
        limit=5,
        score_threshold=0.0,
    )
    assert len(hits) == 1
    assert hits[0].photo_id == photo_id
    assert hits[0].face_index == 0
    store.delete_by_photo(photo_id)


def test_unknown_face_provider_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@localhost:5432/db")
    monkeypatch.setenv("JWT_SECRET", "x" * 32)
    monkeypatch.setenv("STORAGE_ACCESS_KEY", "minio")
    monkeypatch.setenv("STORAGE_SECRET_KEY", "minioadmin")
    monkeypatch.setenv("FACE_DETECTION_PROVIDER", "typo-engine")
    clear_settings_cache()
    clear_provider_caches()
    with pytest.raises(ValueError, match="Unknown FACE_DETECTION_PROVIDER"):
        build_providers()


def test_meta_face_exposes_hardened_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FACE_MATCH_SCORE_THRESHOLD", "0.45")
    monkeypatch.setenv("FACE_MIN_DET_SCORE", "0.50")
    monkeypatch.setenv("FACE_DET_SIZE", "640")
    clear_settings_cache()
    clear_provider_caches()

    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    response = client.get("/meta/face")
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "hash"
    assert body["provider_ok"] is True
    assert body["match_threshold"] == 0.45
    assert body["min_det_score"] == 0.5
    assert body["det_size"] == 640
    assert "embedding_dimension" in body
