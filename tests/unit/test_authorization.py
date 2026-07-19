from __future__ import annotations

from datetime import UTC, datetime

import pytest

from tamilocr_backend.config.constants import Role
from tamilocr_backend.domain.entities.user import UserEntity
from tamilocr_backend.domain.services.authorization import (
    require_admin,
    require_ownership,
    require_role,
)
from tamilocr_backend.shared.exceptions import ForbiddenError


def _make_user(role: Role, user_id: str = 'user-1') -> UserEntity:
    return UserEntity(
        id=user_id,
        username='testuser',
        email='test@example.com',
        hashed_password='hashed',
        role=role,
        is_active=True,
        is_verified=True,
        display_name='Test User',
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


def test_require_admin_with_admin():
    user = _make_user(Role.ADMIN)
    require_admin(user)


def test_require_admin_with_user():
    user = _make_user(Role.USER)
    with pytest.raises(ForbiddenError, match='Admin privileges required'):
        require_admin(user)


def test_require_admin_with_anonymous():
    user = _make_user(Role.ANONYMOUS)
    with pytest.raises(ForbiddenError):
        require_admin(user)


def test_require_ownership_matches():
    user = _make_user(Role.USER, user_id='owner-1')
    require_ownership('owner-1', user)


def test_require_ownership_mismatch():
    user = _make_user(Role.USER, user_id='user-1')
    with pytest.raises(ForbiddenError, match='do not own'):
        require_ownership('owner-1', user)


def test_require_ownership_none_owner():
    user = _make_user(Role.USER, user_id='user-1')
    require_ownership(None, user)


def test_require_role_user_passes_for_user():
    user = _make_user(Role.USER)
    require_role(user, Role.USER)


def test_require_role_user_fails_for_anonymous():
    user = _make_user(Role.ANONYMOUS)
    with pytest.raises(ForbiddenError, match='Requires role'):
        require_role(user, Role.USER)


def test_require_role_admin_fails_for_user():
    user = _make_user(Role.USER)
    with pytest.raises(ForbiddenError):
        require_role(user, Role.ADMIN)


def test_require_role_maintainer_fails_for_contributor():
    user = _make_user(Role.CONTRIBUTOR)
    with pytest.raises(ForbiddenError):
        require_role(user, Role.MAINTAINER)


def test_require_role_higher_role_passes():
    user = _make_user(Role.ADMIN)
    require_role(user, Role.USER)
    require_role(user, Role.CONTRIBUTOR)
    require_role(user, Role.MAINTAINER)
