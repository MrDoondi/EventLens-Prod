from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class StoredObject:
    key: str
    bucket: str


class StorageBackend(ABC):
    """S3-compatible object storage port (MinIO local / R2 production)."""

    @abstractmethod
    def put_bytes(
        self,
        *,
        key: str,
        data: bytes,
        content_type: str,
    ) -> StoredObject:
        raise NotImplementedError

    @abstractmethod
    def get_bytes(self, key: str) -> bytes:
        raise NotImplementedError

    @abstractmethod
    def delete(self, key: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def exists(self, key: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def generate_presigned_url(
        self,
        key: str,
        *,
        expires_in: int = 3600,
    ) -> str:
        raise NotImplementedError
