from __future__ import annotations

from pathlib import Path

from app.ports.face_embedder import DetectedFace, FaceEmbedder


class NullFaceEmbedder(FaceEmbedder):
    """No-op embedder for CI / local when FACE_DETECTION_PROVIDER=off."""

    def detect_and_embed(self, image_path: Path) -> list[DetectedFace]:
        return []
