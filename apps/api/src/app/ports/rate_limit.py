from __future__ import annotations

from abc import ABC, abstractmethod


class RateLimiter(ABC):
    """Distributed rate limiter — Redis only in production paths."""

    @abstractmethod
    def hit(self, key: str, *, limit: int, window_seconds: int) -> bool:
        """
        Record one hit.

        Returns True if allowed, False if limit exceeded.
        """
        raise NotImplementedError
