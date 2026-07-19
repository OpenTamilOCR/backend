from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from tamilocr_backend.application.auth.service import AuthService
from tamilocr_backend.config.constants import Role
from tamilocr_backend.config.settings import Settings
from tamilocr_backend.domain.entities.user import UserEntity
from tamilocr_backend.security.password import hash_password
from tamilocr_backend.shared.exceptions import (
    AuthenticationError,
    ConflictError,
    InvalidTokenError,
    NotFoundError,
)


@pytest.fixture
def settings():
    return Settings(
        TAMILOCR_ENVIRONMENT='testing',
        TAMILOCR_DATABASE_URL='sqlite+aiosqlite://',
        TAMILOCR_REDIS_URL='redis://localhost:6379/0',
        TAMILOCR_CELERY_BROKER_URL='redis://localhost:6379/1',
        TAMILOCR_CELERY_RESULT_BACKEND_URL='redis://localhost:6379/2',
        TAMILOCR_SECRET_KEY='test-secret-for-auth-service',
    )


@pytest.fixture
def user_repo():
    return AsyncMock()


@pytest.fixture
def cache():
    return AsyncMock()


@pytest.fixture
def auth_service(settings, user_repo, cache):
    return AuthService(user_repo=user_repo, settings=settings, cache=cache)


def _make_user(user_id: str = 'user-1', username: str = 'testuser', password: str = 'SecurePass123!') -> UserEntity:
    return UserEntity(
        id=user_id,
        username=username,
        email=f'{username}@example.com',
        hashed_password=hash_password(password),
        role=Role.USER,
        is_active=True,
        is_verified=True,
        display_name='Test User',
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_register_success(auth_service, user_repo):
    user_repo.get_by_username.return_value = None
    user_repo.get_by_email.return_value = None
    user_repo.create.return_value = _make_user()

    from tamilocr_backend.application.auth.schemas import RegisterRequest

    request = RegisterRequest(username='newuser', email='new@example.com', password='SecurePass123!')
    result = await auth_service.register(request)

    assert result.access_token is not None
    assert result.refresh_token is not None
    assert result.expires_in > 0


@pytest.mark.asyncio
async def test_register_duplicate_username(auth_service, user_repo):
    user_repo.get_by_username.return_value = _make_user()
    from tamilocr_backend.application.auth.schemas import RegisterRequest

    request = RegisterRequest(username='testuser', email='other@example.com', password='SecurePass123!')
    with pytest.raises(ConflictError, match='already taken'):
        await auth_service.register(request)


@pytest.mark.asyncio
async def test_register_duplicate_email(auth_service, user_repo):
    user_repo.get_by_username.return_value = None
    user_repo.get_by_email.return_value = _make_user()

    from tamilocr_backend.application.auth.schemas import RegisterRequest

    request = RegisterRequest(username='newuser', email='test@example.com', password='SecurePass123!')
    with pytest.raises(ConflictError, match='already registered'):
        await auth_service.register(request)


@pytest.mark.asyncio
async def test_login_success(auth_service, user_repo):
    user = _make_user()
    user_repo.get_by_username.return_value = user

    from tamilocr_backend.application.auth.schemas import LoginRequest

    result = await auth_service.login(LoginRequest(username='testuser', password='SecurePass123!'))
    assert result.access_token is not None
    assert result.refresh_token is not None


@pytest.mark.asyncio
async def test_login_wrong_password(auth_service, user_repo):
    user = _make_user()
    user_repo.get_by_username.return_value = user

    from tamilocr_backend.application.auth.schemas import LoginRequest

    with pytest.raises(AuthenticationError, match='Invalid username or password'):
        await auth_service.login(LoginRequest(username='testuser', password='WrongPassword123!'))


@pytest.mark.asyncio
async def test_login_nonexistent_user(auth_service, user_repo):
    user_repo.get_by_username.return_value = None

    from tamilocr_backend.application.auth.schemas import LoginRequest

    with pytest.raises(AuthenticationError, match='Invalid username or password'):
        await auth_service.login(LoginRequest(username='nonexistent', password='SomePass123!'))


@pytest.mark.asyncio
async def test_login_deactivated_user(auth_service, user_repo):
    user = _make_user()
    user.is_active = False
    user_repo.get_by_username.return_value = user

    from tamilocr_backend.application.auth.schemas import LoginRequest

    with pytest.raises(AuthenticationError, match='Account is deactivated'):
        await auth_service.login(LoginRequest(username='testuser', password='SecurePass123!'))


@pytest.mark.asyncio
async def test_refresh_success(auth_service, user_repo, cache, settings):
    cache.exists.return_value = False
    user = _make_user()
    user_repo.get.return_value = user

    from tamilocr_backend.security.jwt import create_refresh_token

    refresh = create_refresh_token(subject='user-1', role=Role.USER, settings=settings)

    result = await auth_service.refresh(refresh)
    assert result.access_token is not None
    assert result.refresh_token is not None


@pytest.mark.asyncio
async def test_refresh_revoked_token(auth_service, cache):
    cache.exists.return_value = True

    with pytest.raises(InvalidTokenError):
        await auth_service.refresh('some-refresh-token')


@pytest.mark.asyncio
async def test_refresh_invalid_token_type(auth_service, user_repo, cache, settings):  # noqa: ARG001
    cache.exists.return_value = False

    from tamilocr_backend.security.jwt import create_access_token

    access = create_access_token(subject='user-1', role=Role.USER, settings=settings)

    with pytest.raises(InvalidTokenError):
        await auth_service.refresh(access)


@pytest.mark.asyncio
async def test_refresh_user_not_found(auth_service, user_repo, cache, settings):
    cache.exists.return_value = False
    user_repo.get.return_value = None

    from tamilocr_backend.security.jwt import create_refresh_token

    refresh = create_refresh_token(subject='nonexistent', role=Role.USER, settings=settings)

    with pytest.raises(NotFoundError):
        await auth_service.refresh(refresh)


@pytest.mark.asyncio
async def test_refresh_deactivated_user(auth_service, user_repo, cache, settings):
    cache.exists.return_value = False
    user = _make_user()
    user.is_active = False
    user_repo.get.return_value = user

    from tamilocr_backend.security.jwt import create_refresh_token

    refresh = create_refresh_token(subject='user-1', role=Role.USER, settings=settings)

    with pytest.raises(AuthenticationError, match='Account is deactivated'):
        await auth_service.refresh(refresh)


@pytest.mark.asyncio
async def test_logout_with_cache(auth_service, cache):
    await auth_service.logout('refresh-token-123')
    assert cache.set.called


@pytest.mark.asyncio
async def test_logout_without_cache():
    service = AuthService(user_repo=MagicMock(), settings=MagicMock(), cache=None)
    await service.logout('refresh-token-123')


@pytest.mark.asyncio
async def test_get_current_user_found(auth_service, user_repo):
    user = _make_user()
    user_repo.get.return_value = user

    result = await auth_service.get_current_user('user-1')
    assert result.username == 'testuser'
    assert result.email == 'testuser@example.com'


@pytest.mark.asyncio
async def test_get_current_user_not_found(auth_service, user_repo):
    user_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        await auth_service.get_current_user('nonexistent')
