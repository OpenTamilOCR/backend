# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import json
from typing import Any

from redis.asyncio import ConnectionPool, Redis

from tamilocr_backend.config import Settings

_pool: ConnectionPool | None = None


async def init_redis(settings: Settings) -> None:
    global _pool
    _pool = ConnectionPool.from_url(
        settings.redis_url,
        decode_responses=True,
        socket_timeout=settings.redis_socket_timeout,
        socket_connect_timeout=settings.redis_socket_connect_timeout,
        max_connections=settings.redis_max_connections,
        retry_on_timeout=settings.redis_retry_on_timeout,
    )
    # Verify connectivity
    client = Redis(connection_pool=_pool)
    try:
        await client.ping()
    finally:
        await client.aclose()


async def close_redis() -> None:
    global _pool
    if _pool:
        await _pool.disconnect()
        _pool = None


def is_redis_initialized() -> bool:
    return _pool is not None


async def get_redis_cache() -> RedisCache:
    if _pool is None:
        raise RuntimeError('Redis not initialized. Call init_redis() first.')
    return RedisCache(Redis(connection_pool=_pool))


class RedisCache:
    def __init__(self, client: Redis) -> None:
        self._client = client

    async def get(self, key: str) -> Any | None:
        data = await self._client.get(key)
        if data is None:
            return None
        return json.loads(data)

    async def set(self, key: str, value: Any, ttl: int = 300) -> None:
        data = json.dumps(value)
        await self._client.setex(key, ttl, data)

    async def delete(self, key: str) -> None:
        await self._client.delete(key)

    async def exists(self, key: str) -> bool:
        return await self._client.exists(key) > 0

    async def ping(self) -> bool:
        return await self._client.ping()

    async def clear_pattern(self, pattern: str) -> None:
        cursor = 0
        while True:
            cursor, keys = await self._client.scan(cursor=cursor, match=pattern)
            if keys:
                await self._client.delete(*keys)
            if cursor == 0:
                break
