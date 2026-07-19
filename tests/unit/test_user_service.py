from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from tamilocr_backend.application.user.service import UserService
from tamilocr_backend.config.constants import Role
from tamilocr_backend.domain.entities.user import UserEntity
from tamilocr_backend.security.password import hash_password
from tamilocr_backend.shared.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)


@pytest.fixture
def user_repo():
    return AsyncMock()


@pytest.fixture
def user_service(user_repo):
    return UserService(user_repo=user_repo)


def _make_user(user_id: str = 'user-1', username: str = 'testuser') -> UserEntity:
    return UserEntity(
        id=user_id,
        username=username,
        email=f'{username}@example.com',
        hashed_password=hash_password('SecurePass123!'),
        role=Role.USER,
        is_active=True,
        is_verified=True,
        display_name='Test User',
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_get_profile_found(user_service, user_repo):
    user = _make_user()
    user_repo.get.return_value = user
    result = await user_service.get_profile('user-1')
    assert result.username == 'testuser'


@pytest.mark.asyncio
async def test_get_profile_not_found(user_service, user_repo):
    user_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        await user_service.get_profile('nonexistent')


@pytest.mark.asyncio
async def test_update_profile_display_name(user_service, user_repo):
    user = _make_user()
    user_repo.get.return_value = user
    user_repo.update.return_value = user

    from tamilocr_backend.application.user.schemas import UpdateProfileRequest

    request = UpdateProfileRequest(display_name='New Name')
    result = await user_service.update_profile('user-1', request)
    assert result.display_name == 'New Name'


@pytest.mark.asyncio
async def test_update_profile_email_conflict(user_service, user_repo):
    user = _make_user()
    user_repo.get.return_value = user
    user_repo.get_by_email.return_value = _make_user(user_id='other', username='other')

    from tamilocr_backend.application.user.schemas import UpdateProfileRequest

    request = UpdateProfileRequest(email='other@example.com')
    with pytest.raises(ConflictError, match='already in use'):
        await user_service.update_profile('user-1', request)


@pytest.mark.asyncio
async def test_update_profile_not_found(user_service, user_repo):
    user_repo.get.return_value = None
    from tamilocr_backend.application.user.schemas import UpdateProfileRequest

    with pytest.raises(NotFoundError):
        await user_service.update_profile('nonexistent', UpdateProfileRequest(display_name='Name'))


@pytest.mark.asyncio
async def test_change_password_success(user_service, user_repo):
    user = _make_user()
    user_repo.get.return_value = user
    user_repo.update.return_value = user

    from tamilocr_backend.application.user.schemas import ChangePasswordRequest

    await user_service.change_password(
        'user-1',
        ChangePasswordRequest(
            current_password='SecurePass123!',
            new_password='NewSecurePass456!',
        ),
    )
    assert user_repo.update.called


@pytest.mark.asyncio
async def test_change_password_wrong_current(user_service, user_repo):
    user = _make_user()
    user_repo.get.return_value = user

    from tamilocr_backend.application.user.schemas import ChangePasswordRequest

    with pytest.raises(ValidationError, match='Current password is incorrect'):
        await user_service.change_password(
            'user-1',
            ChangePasswordRequest(
                current_password='WrongPassword!',
                new_password='NewPass123!',
            ),
        )


@pytest.mark.asyncio
async def test_change_password_user_not_found(user_service, user_repo):
    user_repo.get.return_value = None
    from tamilocr_backend.application.user.schemas import ChangePasswordRequest

    with pytest.raises(NotFoundError):
        await user_service.change_password(
            'nonexistent',
            ChangePasswordRequest(
                current_password='OldPass1!',
                new_password='NewPass1!',
            ),
        )


@pytest.mark.asyncio
async def test_list_users_admin(user_service, user_repo):
    user_repo.list.return_value = ([_make_user(), _make_user(user_id='u2', username='u2')], 2)
    result = await user_service.list_users('admin-1', Role.ADMIN)
    assert result.total == 2


@pytest.mark.asyncio
async def test_list_users_non_admin(user_service):
    with pytest.raises(ForbiddenError, match='Admin privileges required'):
        await user_service.list_users('user-1', Role.USER)


@pytest.mark.asyncio
async def test_get_user_by_id_admin(user_service, user_repo):
    user = _make_user()
    user_repo.get.return_value = user
    result = await user_service.get_user_by_id(Role.ADMIN, 'user-1')
    assert result.id == 'user-1'


@pytest.mark.asyncio
async def test_get_user_by_id_non_admin(user_service):
    with pytest.raises(ForbiddenError):
        await user_service.get_user_by_id(Role.USER, 'user-1')


@pytest.mark.asyncio
async def test_deactivate_user(user_service, user_repo):
    user = _make_user()
    user_repo.get.return_value = user
    await user_service.deactivate_user(Role.ADMIN, 'user-1')
    assert user.is_active is False


@pytest.mark.asyncio
async def test_deactivate_user_non_admin(user_service):
    with pytest.raises(ForbiddenError):
        await user_service.deactivate_user(Role.USER, 'user-1')


@pytest.mark.asyncio
async def test_deactivate_user_not_found(user_service, user_repo):
    user_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        await user_service.deactivate_user(Role.ADMIN, 'nonexistent')
