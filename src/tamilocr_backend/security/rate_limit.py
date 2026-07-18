# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import time
from collections import defaultdict

from redis.asyncio import Redis


class RateLimiter:
    """In-memory rate limiter for single-process testing or fallback."""

    def __init__(self, default_limit: int = 60, window_seconds: int = 60) -> None:
        self.default_limit = default_limit
        self.window_seconds = window_seconds
        self._buckets: dict[str, list[float]] = defaultdict(list)

    def check(self, key: str, limit: int | None = None, window: int | None = None) -> tuple[bool, int]:
        max_requests = limit or self.default_limit
        time_window = window or self.window_seconds
        now = time.time()
        cutoff = now - time_window

        bucket = self._buckets[key]
        bucket[:] = [t for t in bucket if t > cutoff]

        if len(bucket) >= max_requests:
            return False, int(bucket[0] + time_window - now)

        bucket.append(now)
        return True, 0

    def get_remaining(self, key: str, limit: int | None = None, window: int | None = None) -> int:
        max_requests = limit or self.default_limit
        time_window = window or self.window_seconds
        cutoff = time.time() - time_window
        bucket = self._buckets[key]
        bucket[:] = [t for t in bucket if t > cutoff]
        return max(0, max_requests - len(bucket))


class RedisRateLimiter:
    """Redis-backed sliding window rate limiter. Works across multiple workers and pods."""

    def __init__(
        self,
        redis: Redis,
        default_limit: int = 60,
        window_seconds: int = 60,
        key_prefix: str = 'rl:',
    ) -> None:
        self._redis = redis
        self.default_limit = default_limit
        self.window_seconds = window_seconds
        self._key_prefix = key_prefix

    async def check(self, key: str, limit: int | None = None, window: int | None = None) -> tuple[bool, int]:
        max_requests = limit or self.default_limit
        time_window = window or self.window_seconds
        full_key = f'{self._key_prefix}{key}'

        count = await self._redis.incr(full_key)
        if count == 1:
            await self._redis.expire(full_key, time_window)

        if count > max_requests:
            ttl = await self._redis.ttl(full_key)
            return False, max(ttl, 1)

        return True, 0

    async def get_remaining(self, key: str, limit: int | None = None) -> int:
        max_requests = limit or self.default_limit
        full_key = f'{self._key_prefix}{key}'
        count = await self._redis.get(full_key)
        current = int(count) if count else 0
        return max(0, max_requests - current)
