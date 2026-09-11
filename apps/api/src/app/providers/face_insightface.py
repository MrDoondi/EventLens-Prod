from __future__ import annotations

from pathlib import Path

from app.core.config import get_settings
from app.ports.face_embedder import DetectedFace, FaceEmbedder


class InsightFaceEmbedder(FaceEmbedder):
    """Lazy InsightFace buffalo_l embedder (optional heavy dependency)."""

    def __init__(self, *, det_size: int | None = None) -> None:
        self._app = None
        self._det_size = det_size if det_size is not None else get_settings().FACE_DET_SIZE

    def _get_app(self):
        if self._app is not None:
            return self._app
        try:
            from insightface.app import FaceAnalysis
        except ImportError as exc:
            raise RuntimeError(
                "InsightFace is not installed. Install insightface + onnxruntime "
                "or set FACE_DETECTION_PROVIDER=off|hash."
            ) from exc

        size = max(160, int(self._det_size))
        try:
            app = FaceAnalysis(
                name="buffalo_l",
                providers=["CPUExecutionProvider"],
            )
            app.prepare(ctx_id=-1, det_size=(size, size))
        except Exception as exc:
            raise RuntimeError(
                f"Failed to initialize InsightFace buffalo_l (det_size={size}): {exc}"
            ) from exc
        self._app = app
        return self._app

    def detect_and_embed(self, image_path: Path) -> list[DetectedFace]:
        import cv2
        import numpy as np

        image = cv2.imread(str(image_path))
        if image is None:
            raise ValueError(f"Unable to read image at {image_path}")

        detected: list[DetectedFace] = []
        for face in self._get_app().get(image):
            embedding = face.normed_embedding
            if embedding is None:
                continue
            vector = np.asarray(embedding, dtype=float).tolist()
            bbox_raw = tuple(float(v) for v in face.bbox.tolist())
            detected.append(
                DetectedFace(
                    embedding=vector,
                    bbox=(bbox_raw[0], bbox_raw[1], bbox_raw[2], bbox_raw[3]),
                    det_score=float(face.det_score),
                )
            )
        return detected
