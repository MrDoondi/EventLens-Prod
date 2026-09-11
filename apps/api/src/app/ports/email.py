from __future__ import annotations

from abc import ABC, abstractmethod


class EmailBackend(ABC):
    @abstractmethod
    def send(
        self,
        *,
        to: str,
        subject: str,
        body: str,
    ) -> None:
        raise NotImplementedError
