from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from jose import jwt as jose_jwt

from tamilocr_backend.config.constants import Role
from tamilocr_backend.config.settings import Settings
from tamilocr_backend.security.jwt import (
    JWTClaims,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from tamilocr_backend.security.password import (
    generate_api_key,
    hash_password,
    verify_api_key,
    verify_password,
)
from tamilocr_backend.security.rate_limit import RateLimiter, RedisRateLimiter
from tamilocr_backend.shared.exceptions import InvalidTokenError

# --- Password ---


def test_hash_and_verify_password():
    hashed = hash_password('SecurePass123!')
    assert hashed != 'SecurePass123!'
    assert verify_password('SecurePass123!', hashed) is True


def test_verify_wrong_password():
    hashed = hash_password('CorrectPass1!')
    assert verify_password('WrongPass1!', hashed) is False


def test_generate_api_key():
    key, key_hash = generate_api_key()
    assert key.startswith('tamilocr_')
    assert len(key) > 20
    assert verify_api_key(key, key_hash) is True


def test_verify_api_key_fails():
    key, _ = generate_api_key()
    wrong_hash = 'a' * 64
    assert verify_api_key(key, wrong_hash) is False


# --- JWT ---


@pytest.fixture
def settings():
    return Settings(
        TAMILOCR_ENVIRONMENT='testing',
        TAMILOCR_DATABASE_URL='sqlite+aiosqlite://',
        TAMILOCR_REDIS_URL='redis://localhost:6379/0',
        TAMILOCR_CELERY_BROKER_URL='redis://localhost:6379/1',
        TAMILOCR_CELERY_RESULT_BACKEND_URL='redis://localhost:6379/2',
        TAMILOCR_SECRET_KEY='test-secret-key-for-jwt-tests',
    )


def test_create_access_token(settings):
    token = create_access_token(subject='user-123', role=Role.USER, settings=settings)
    assert isinstance(token, str)
    assert len(token.split('.')) == 3

    claims = decode_token(token, settings)
    assert claims.sub == 'user-123'
    assert claims.role == Role.USER
    assert claims.token_type == 'access'


def test_create_refresh_token(settings):
    token = create_refresh_token(subject='user-123', role=Role.ADMIN, settings=settings)
    claims = decode_token(token, settings)
    assert claims.sub == 'user-123'
    assert claims.role == Role.ADMIN
    assert claims.token_type == 'refresh'


def test_decode_invalid_token(settings):
    with pytest.raises(InvalidTokenError):
        decode_token('invalid.token.here', settings)


def test_decode_tampered_token(settings):
    token = create_access_token(subject='user-1', role=Role.USER, settings=settings)
    parts = token.split('.')
    tampered = parts[0] + '.' + parts[1] + '.invalidsignature'
    with pytest.raises(InvalidTokenError):
        decode_token(tampered, settings)


def test_jwt_claims_to_dict():
    exp = datetime.now(UTC) + timedelta(hours=1)
    claims = JWTClaims(sub='user-1', role=Role.ADMIN, token_type='access', exp=exp, custom='value')
    d = claims.to_dict()
    assert d['sub'] == 'user-1'
    assert d['role'] == 'admin'
    assert d['token_type'] == 'access'
    assert d['exp'] == exp
    assert d['custom'] == 'value'


def test_refresh_token_not_accepted_as_access(settings):
    refresh = create_refresh_token(subject='user-1', role=Role.USER, settings=settings)
    claims = decode_token(refresh, settings)
    assert claims.token_type == 'refresh'


def test_token_with_missing_sub(settings):
    payload = {'role': 'user', 'token_type': 'access', 'exp': datetime.now(UTC) + timedelta(hours=1)}
    token = jose_jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)
    claims = decode_token(token, settings)
    assert claims.sub == ''


# --- Rate Limiter (In-Memory) ---


def test_rate_limiter_allows_within_limit():
    limiter = RateLimiter(default_limit=5, window_seconds=60)
    for _ in range(5):
        allowed, _ = limiter.check('key-1')
        assert allowed is True


def test_rate_limiter_blocks_excess():
    limiter = RateLimiter(default_limit=3, window_seconds=60)
    for _ in range(3):
        limiter.check('key-1')
    allowed, retry_after = limiter.check('key-1')
    assert allowed is False
    assert retry_after > 0


def test_rate_limiter_different_keys_independent():
    limiter = RateLimiter(default_limit=2, window_seconds=60)
    for _ in range(2):
        assert limiter.check('key-a')[0] is True
        assert limiter.check('key-b')[0] is True
    assert limiter.check('key-a')[0] is False
    assert limiter.check('key-b')[0] is False


def test_rate_limiter_remaining():
    limiter = RateLimiter(default_limit=5, window_seconds=60)
    assert limiter.get_remaining('key-1') == 5
    limiter.check('key-1')
    assert limiter.get_remaining('key-1') == 4


def test_rate_limiter_window_expiry():
    limiter = RateLimiter(default_limit=2, window_seconds=1)
    assert limiter.check('key-1')[0] is True
    assert limiter.check('key-1')[0] is True
    assert limiter.check('key-1')[0] is False

    import time

    time.sleep(1.1)
    assert limiter.check('key-1')[0] is True


def test_rate_limiter_custom_limit():
    limiter = RateLimiter(default_limit=10, window_seconds=60)
    for _ in range(5):
        assert limiter.check('key-1', limit=5)[0] is True
    assert limiter.check('key-1', limit=5)[0] is False


# --- Redis Rate Limiter (mocked) ---


@pytest.mark.asyncio
async def test_redis_rate_limiter_allows():
    from unittest.mock import AsyncMock, MagicMock

    import redis.asyncio as aioredis

    mock_redis = MagicMock(spec=aioredis.Redis)
    mock_redis.incr = AsyncMock(return_value=1)
    mock_redis.expire = AsyncMock(return_value=True)

    limiter = RedisRateLimiter(mock_redis, default_limit=10, window_seconds=60)
    allowed, retry_after = await limiter.check('key-1')
    assert allowed is True
    assert retry_after == 0


@pytest.mark.asyncio
async def test_redis_rate_limiter_blocks():
    from unittest.mock import AsyncMock, MagicMock

    import redis.asyncio as aioredis

    mock_redis = MagicMock(spec=aioredis.Redis)
    mock_redis.incr = AsyncMock(return_value=11)
    mock_redis.expire = AsyncMock(return_value=True)
    mock_redis.ttl = AsyncMock(return_value=30)

    limiter = RedisRateLimiter(mock_redis, default_limit=10, window_seconds=60)
    allowed, retry_after = await limiter.check('key-1')
    assert allowed is False
    assert retry_after == 30


@pytest.mark.asyncio
async def test_redis_rate_limiter_remaining():
    from unittest.mock import AsyncMock, MagicMock

    import redis.asyncio as aioredis

    mock_redis = MagicMock(spec=aioredis.Redis)
    mock_redis.get = AsyncMock(return_value='5')

    limiter = RedisRateLimiter(mock_redis, default_limit=10, window_seconds=60)
    remaining = await limiter.get_remaining('key-1')
    assert remaining == 5


@pytest.mark.asyncio
async def test_redis_rate_limiter_remaining_no_key():
    from unittest.mock import AsyncMock, MagicMock

    import redis.asyncio as aioredis

    mock_redis = MagicMock(spec=aioredis.Redis)
    mock_redis.get = AsyncMock(return_value=None)

    limiter = RedisRateLimiter(mock_redis, default_limit=10, window_seconds=60)
    remaining = await limiter.get_remaining('key-1')
    assert remaining == 10
