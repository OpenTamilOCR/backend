from __future__ import annotations

import pytest
from pydantic import ValidationError

from tamilocr_backend.config.constants import Environment, StorageBackend
from tamilocr_backend.config.settings import Settings


def test_default_settings():
    s = Settings(
        TAMILOCR_ENVIRONMENT=Environment.TESTING,
        TAMILOCR_DATABASE_URL='sqlite+aiosqlite://',
        TAMILOCR_REDIS_URL='redis://localhost:6379/0',
        TAMILOCR_CELERY_BROKER_URL='redis://localhost:6379/1',
        TAMILOCR_CELERY_RESULT_BACKEND_URL='redis://localhost:6379/2',
        TAMILOCR_SECRET_KEY='test-secret-key',
        TAMILOCR_RATE_LIMIT_ENABLED=True,
    )
    assert s.environment == Environment.TESTING
    assert s.app_name == 'TamilOCR Backend'
    assert s.debug is False
    assert s.database_pool_size == 20
    assert s.database_pool_recycle == 3600
    assert s.redis_socket_timeout == 5
    assert s.redis_max_connections == 50
    assert s.rate_limit_enabled is True
    assert s.search_backend == 'postgres'
    assert s.storage_backend == StorageBackend.LOCAL


def test_storage_local_path_resolved():
    s = Settings(
        TAMILOCR_ENVIRONMENT=Environment.TESTING,
        TAMILOCR_DATABASE_URL='sqlite+aiosqlite://',
        TAMILOCR_REDIS_URL='redis://localhost:6379/0',
        TAMILOCR_CELERY_BROKER_URL='redis://localhost:6379/1',
        TAMILOCR_CELERY_RESULT_BACKEND_URL='redis://localhost:6379/2',
        TAMILOCR_SECRET_KEY='test-secret-key',
        TAMILOCR_STORAGE_LOCAL_PATH='/tmp/test-storage',
    )
    assert str(s.storage_local_path_resolved) == '/tmp/test-storage'


def test_database_url_sync():
    s = Settings(
        TAMILOCR_ENVIRONMENT=Environment.TESTING,
        TAMILOCR_DATABASE_URL='postgresql+asyncpg://user:pass@host:5432/db',
        TAMILOCR_REDIS_URL='redis://localhost:6379/0',
        TAMILOCR_CELERY_BROKER_URL='redis://localhost:6379/1',
        TAMILOCR_CELERY_RESULT_BACKEND_URL='redis://localhost:6379/2',
        TAMILOCR_SECRET_KEY='test-secret-key',
    )
    assert s.database_url_sync == 'postgresql://user:pass@host:5432/db'


def test_is_development():
    s = Settings(
        TAMILOCR_ENVIRONMENT=Environment.DEVELOPMENT,
        TAMILOCR_DATABASE_URL='sqlite+aiosqlite://',
        TAMILOCR_REDIS_URL='redis://localhost:6379/0',
        TAMILOCR_CELERY_BROKER_URL='redis://localhost:6379/1',
        TAMILOCR_CELERY_RESULT_BACKEND_URL='redis://localhost:6379/2',
        TAMILOCR_SECRET_KEY='dev-secret-key',
    )
    assert s.is_development is True
    assert s.is_production is False
    assert s.is_testing is False


def test_is_production():
    s = Settings(
        TAMILOCR_ENVIRONMENT=Environment.PRODUCTION,
        TAMILOCR_DATABASE_URL='postgresql+asyncpg://user:pass@host:5432/db',
        TAMILOCR_REDIS_URL='redis://localhost:6379/0',
        TAMILOCR_CELERY_BROKER_URL='redis://localhost:6379/1',
        TAMILOCR_CELERY_RESULT_BACKEND_URL='redis://localhost:6379/2',
        TAMILOCR_SECRET_KEY='strong-production-secret-0123456789abcdef',
        TAMILOCR_API_CORS_ORIGINS=['https://app.example.com'],
    )
    assert s.is_production is True


def test_production_rejects_weak_secret():
    with pytest.raises(ValidationError, match='SECRET_KEY must be set'):
        Settings(
            TAMILOCR_ENVIRONMENT=Environment.PRODUCTION,
            TAMILOCR_DATABASE_URL='postgresql+asyncpg://user:pass@host:5432/db',
            TAMILOCR_REDIS_URL='redis://localhost:6379/0',
            TAMILOCR_CELERY_BROKER_URL='redis://localhost:6379/1',
            TAMILOCR_CELERY_RESULT_BACKEND_URL='redis://localhost:6379/2',
            TAMILOCR_SECRET_KEY='change-me',
        )


def test_production_rejects_wildcard_cors():
    with pytest.raises(ValidationError, match='CORS_ORIGINS'):
        Settings(
            TAMILOCR_ENVIRONMENT=Environment.PRODUCTION,
            TAMILOCR_DATABASE_URL='postgresql+asyncpg://user:pass@host:5432/db',
            TAMILOCR_REDIS_URL='redis://localhost:6379/0',
            TAMILOCR_CELERY_BROKER_URL='redis://localhost:6379/1',
            TAMILOCR_CELERY_RESULT_BACKEND_URL='redis://localhost:6379/2',
            TAMILOCR_SECRET_KEY='strong-production-secret-0123456789abcdef',
            TAMILOCR_API_CORS_ORIGINS=['*'],
        )


def test_production_rejects_debug():
    with pytest.raises(ValidationError):
        Settings(
            TAMILOCR_ENVIRONMENT=Environment.PRODUCTION,
            TAMILOCR_DATABASE_URL='postgresql+asyncpg://user:pass@host:5432/db',
            TAMILOCR_REDIS_URL='redis://localhost:6379/0',
            TAMILOCR_CELERY_BROKER_URL='redis://localhost:6379/1',
            TAMILOCR_CELERY_RESULT_BACKEND_URL='redis://localhost:6379/2',
            TAMILOCR_SECRET_KEY='strong-production-secret-0123456789abcdef',
            TAMILOCR_DEBUG=True,
            TAMILOCR_API_CORS_ORIGINS=['https://app.example.com'],
        )


def test_invalid_log_level():
    with pytest.raises(ValidationError):
        Settings(
            TAMILOCR_ENVIRONMENT=Environment.TESTING,
            TAMILOCR_DATABASE_URL='sqlite+aiosqlite://',
            TAMILOCR_REDIS_URL='redis://localhost:6379/0',
            TAMILOCR_CELERY_BROKER_URL='redis://localhost:6379/1',
            TAMILOCR_CELERY_RESULT_BACKEND_URL='redis://localhost:6379/2',
            TAMILOCR_SECRET_KEY='test-secret-key',
            TAMILOCR_LOG_LEVEL='INVALID',
        )


def test_log_level_case_normalized():
    s = Settings(
        TAMILOCR_ENVIRONMENT=Environment.TESTING,
        TAMILOCR_DATABASE_URL='sqlite+aiosqlite://',
        TAMILOCR_REDIS_URL='redis://localhost:6379/0',
        TAMILOCR_CELERY_BROKER_URL='redis://localhost:6379/1',
        TAMILOCR_CELERY_RESULT_BACKEND_URL='redis://localhost:6379/2',
        TAMILOCR_SECRET_KEY='test-secret-key',
        TAMILOCR_LOG_LEVEL='debug',
    )
    assert s.log_level == 'DEBUG'


def test_forbid_extra():
    with pytest.raises(ValidationError):
        Settings(
            TAMILOCR_ENVIRONMENT=Environment.TESTING,
            TAMILOCR_DATABASE_URL='sqlite+aiosqlite://',
            TAMILOCR_REDIS_URL='redis://localhost:6379/0',
            TAMILOCR_CELERY_BROKER_URL='redis://localhost:6379/1',
            TAMILOCR_CELERY_RESULT_BACKEND_URL='redis://localhost:6379/2',
            TAMILOCR_SECRET_KEY='test-secret-key',
            TAMILOCR_UNKNOWN_VAR='value',
        )
