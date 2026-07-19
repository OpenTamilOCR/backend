# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import os

# Must be set before any imports that call Settings() or configure_celery()
os.environ.setdefault('TAMILOCR_ENVIRONMENT', 'testing')
os.environ.setdefault('TAMILOCR_DATABASE_URL', 'sqlite+aiosqlite://')
os.environ.setdefault('TAMILOCR_REDIS_URL', 'redis://localhost:6379/15')
os.environ.setdefault('TAMILOCR_CELERY_BROKER_URL', 'redis://localhost:6379/15')
os.environ.setdefault('TAMILOCR_CELERY_RESULT_BACKEND_URL', 'redis://localhost:6379/15')
os.environ.setdefault('TAMILOCR_SECRET_KEY', 'test-secret-key-not-for-production')
os.environ.setdefault('TAMILOCR_OTEL_ENABLED', 'false')
os.environ.setdefault('TAMILOCR_RATE_LIMIT_ENABLED', 'false')
os.environ.setdefault('TAMILOCR_SEND_USAGE_STATS', 'false')
os.environ.setdefault('TAMILOCR_OTEL_ENABLED', 'false')
os.environ.setdefault('TAMILOCR_STORAGE_LOCAL_PATH', '/tmp/tamilocr-test-storage')

from collections.abc import AsyncGenerator
from datetime import UTC, datetime

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.ext.compiler import compiles

from tamilocr_backend.config import get_settings
from tamilocr_backend.config.constants import Environment, Role
from tamilocr_backend.config.settings import Settings
from tamilocr_backend.domain.entities.user import UserEntity
from tamilocr_backend.infrastructure.database.base import Base
from tamilocr_backend.infrastructure.database.session import session_makers
from tamilocr_backend.main import create_app
from tamilocr_backend.security.jwt import create_access_token
from tamilocr_backend.security.password import hash_password


@compiles(postgresql.JSONB, 'sqlite')
def _compile_jsonb_sqlite(element, compiler, **kw):
    return compiler.visit_JSON(element, **kw)


@compiles(postgresql.TSVECTOR, 'sqlite')
def _compile_tsvector_sqlite(element, compiler, **kw):  # noqa: ARG001
    return 'TEXT'


@pytest.fixture(scope='session')
def settings() -> Settings:
    return Settings(
        TAMILOCR_ENVIRONMENT=Environment.TESTING,
        TAMILOCR_DATABASE_URL='sqlite+aiosqlite://',
        TAMILOCR_REDIS_URL='redis://localhost:6379/15',
        TAMILOCR_CELERY_BROKER_URL='redis://localhost:6379/15',
        TAMILOCR_CELERY_RESULT_BACKEND_URL='redis://localhost:6379/15',
        TAMILOCR_SECRET_KEY='test-secret-key-not-for-production',
        TAMILOCR_OTEL_ENABLED=False,
        TAMILOCR_RATE_LIMIT_ENABLED=False,
        TAMILOCR_STORAGE_LOCAL_PATH='/tmp/tamilocr-test-storage',
    )


@pytest_asyncio.fixture
async def db_engine(settings: Settings):
    engine = create_async_engine(
        settings.database_url,
        echo=False,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    maker = async_sessionmaker(
        db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    session = maker()
    try:
        yield session
    finally:
        await session.close()


@pytest_asyncio.fixture
async def client(settings: Settings, db_engine) -> AsyncGenerator[AsyncClient, None]:
    session_makers['default'] = async_sessionmaker(
        db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url='http://test') as ac:
        yield ac
    session_makers.pop('default', None)


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession) -> UserEntity:
    user = UserEntity(
        username='testuser',
        email='test@example.com',
        hashed_password=hash_password('SecurePass123!'),
        role=Role.USER,
        is_active=True,
        is_verified=True,
        display_name='Test User',
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    from tamilocr_backend.infrastructure.repositories.user_repository import SQLUserRepository

    repo = SQLUserRepository(db_session)
    created = await repo.create(user)
    await db_session.commit()
    return created


@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession) -> UserEntity:
    user = UserEntity(
        username='adminuser',
        email='admin@example.com',
        hashed_password=hash_password('AdminPass123!'),
        role=Role.ADMIN,
        is_active=True,
        is_verified=True,
        display_name='Admin User',
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    from tamilocr_backend.infrastructure.repositories.user_repository import SQLUserRepository

    repo = SQLUserRepository(db_session)
    created = await repo.create(user)
    await db_session.commit()
    return created


@pytest.fixture
def auth_headers(test_user: UserEntity, settings: Settings) -> dict[str, str]:
    token = create_access_token(
        subject=test_user.id,
        role=test_user.role,
        settings=settings,
    )
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture
def admin_auth_headers(admin_user: UserEntity, settings: Settings) -> dict[str, str]:
    token = create_access_token(
        subject=admin_user.id,
        role=admin_user.role,
        settings=settings,
    )
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture
def sample_user_payload() -> dict:
    return {
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'SecurePass123!',
        'display_name': 'Test User',
    }


@pytest.fixture
def cleanup_storage():
    yield
    import shutil

    shutil.rmtree('/tmp/tamilocr-test-storage', ignore_errors=True)
