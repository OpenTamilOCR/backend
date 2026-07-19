from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
import redis.asyncio as aioredis

from tamilocr_backend.infrastructure.cache.redis import RedisCache


@pytest.fixture
def mock_redis():
    return MagicMock(spec=aioredis.Redis)


@pytest.fixture
def cache(mock_redis):
    return RedisCache(mock_redis)


@pytest.mark.asyncio
async def test_get_existing_key(cache, mock_redis):
    mock_redis.get = AsyncMock(return_value='"cached-value"')
    result = await cache.get('my-key')
    assert result == 'cached-value'
    mock_redis.get.assert_called_once_with('my-key')


@pytest.mark.asyncio
async def test_get_missing_key(cache, mock_redis):
    mock_redis.get = AsyncMock(return_value=None)
    result = await cache.get('missing-key')
    assert result is None


@pytest.mark.asyncio
async def test_set_value(cache, mock_redis):
    mock_redis.setex = AsyncMock()
    await cache.set('my-key', {'nested': 'data'}, ttl=600)
    mock_redis.setex.assert_called_once()
    args, kwargs = mock_redis.setex.call_args
    assert args[0] == 'my-key'
    assert args[1] == 600


@pytest.mark.asyncio
async def test_delete(cache, mock_redis):
    mock_redis.delete = AsyncMock(return_value=1)
    await cache.delete('my-key')
    mock_redis.delete.assert_called_once_with('my-key')


@pytest.mark.asyncio
async def test_exists_true(cache, mock_redis):
    mock_redis.exists = AsyncMock(return_value=1)
    assert await cache.exists('my-key') is True


@pytest.mark.asyncio
async def test_exists_false(cache, mock_redis):
    mock_redis.exists = AsyncMock(return_value=0)
    assert await cache.exists('my-key') is False


@pytest.mark.asyncio
async def test_ping(cache, mock_redis):
    mock_redis.ping = AsyncMock(return_value=True)
    assert await cache.ping() is True


@pytest.mark.asyncio
async def test_clear_pattern(cache, mock_redis):
    mock_redis.scan = AsyncMock(
        side_effect=[
            (0, ['key:1', 'key:2']),
        ]
    )
    mock_redis.delete = AsyncMock(return_value=2)
    await cache.clear_pattern('key:*')
    mock_redis.delete.assert_called_once_with('key:1', 'key:2')


@pytest.mark.asyncio
async def test_clear_pattern_multiple_pages(cache, mock_redis):
    mock_redis.scan = AsyncMock(
        side_effect=[
            (5, ['key:1']),
            (0, ['key:2']),
        ]
    )
    mock_redis.delete = AsyncMock(return_value=1)
    await cache.clear_pattern('key:*')
    assert mock_redis.delete.call_count == 2
