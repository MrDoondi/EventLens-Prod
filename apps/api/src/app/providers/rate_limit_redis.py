from __future__ import annotations

import redis

from app.ports.rate_limit import RateLimiter


class RedisRateLimiter(RateLimiter):
    def __init__(self, redis_url: str) -> None:
        self._client = redis.Redis.from_url(redis_url, decode_responses=True)

    def hit(self, key: str, *, limit: int, window_seconds: int) -> bool:
        pipe = self._client.pipeline()
        redis_key = f"ratelimit:{key}"
        pipe.incr(redis_key)
        pipe.expire(redis_key, window_seconds, nx=True)
        count, _ = pipe.execute()
        return int(count) <= limit
