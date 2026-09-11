from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class FacePoint:
    photo_id: UUID
    gallery_id: UUID
    org_id: UUID
    embedding: list[float]
    face_index: int = 0
    det_score: float = 0.0
    bbox: tuple[float, float, float, float] | None = None


@dataclass(frozen=True)
class FaceSearchHit:
    photo_id: UUID
    score: float
    face_index: int | None = None


class VectorStore(ABC):
    """Face embedding store (Qdrant)."""

    @abstractmethod
    def ensure_collection(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def upsert_faces(self, points: list[FacePoint]) -> None:
        raise NotImplementedError

    @abstractmethod
    def delete_by_photo(self, photo_id: UUID) -> None:
        raise NotImplementedError

    @abstractmethod
    def replace_photo_faces(self, photo_id: UUID, points: list[FacePoint]) -> int:
        """Delete existing vectors for photo, then upsert. Returns face count."""
        raise NotImplementedError

    @abstractmethod
    def search(
        self,
        *,
        gallery_id: UUID,
        embedding: list[float],
        limit: int,
        score_threshold: float,
    ) -> list[FaceSearchHit]:
        raise NotImplementedError
