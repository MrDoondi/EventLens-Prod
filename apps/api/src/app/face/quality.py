from __future__ import annotations

from app.core.config import get_settings
from app.ports.face_embedder import DetectedFace


def filter_quality_faces(faces: list[DetectedFace]) -> list[DetectedFace]:
    """Drop low-confidence detections before index / find-me."""
    min_score = get_settings().FACE_MIN_DET_SCORE
    return [face for face in faces if face.det_score >= min_score]
