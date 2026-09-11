from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image

from app.core.config import get_settings
from app.ports.face_embedder import DetectedFace, FaceEmbedder


class HashFaceEmbedder(FaceEmbedder):
    """Deterministic fake embedder for local/CI without InsightFace.

    Produces one synthetic face embedding from image bytes so Qdrant
    index + find-me can be exercised end-to-end.
    """

    def detect_and_embed(self, image_path: Path) -> list[DetectedFace]:
        data = image_path.read_bytes()
        dim = get_settings().FACE_EMBEDDING_DIMENSION
        digest = hashlib.sha256(data).digest()
        # Expand digest into a unit-ish vector of length dim
        raw = (digest * ((dim // len(digest)) + 1))[:dim]
        embedding = [((b / 255.0) * 2.0) - 1.0 for b in raw]
        norm = sum(v * v for v in embedding) ** 0.5 or 1.0
        embedding = [v / norm for v in embedding]

        width, height = 1, 1
        try:
            with Image.open(image_path) as image:
                width, height = image.size
        except Exception:
            pass

        return [
            DetectedFace(
                embedding=embedding,
                bbox=(0.0, 0.0, float(width), float(height)),
                det_score=1.0,
            )
        ]
