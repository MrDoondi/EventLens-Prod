from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DetectedFace:
    embedding: list[float]
    bbox: tuple[float, float, float, float] | None = None
    det_score: float = 0.0


class FaceEmbedder(ABC):
    """Detect faces and produce embeddings for indexing / find-me."""

    @abstractmethod
    def detect_and_embed(self, image_path: Path) -> list[DetectedFace]:
        raise NotImplementedError
