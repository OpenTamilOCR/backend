# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from tamilocr_backend.application.auth.schemas import UserResponse
from tamilocr_backend.application.user.schemas import (
    ChangePasswordRequest,
    PaginatedUserResponse,
    UpdateProfileRequest,
    UserListResponse,
)
from tamilocr_backend.config.constants import Role
from tamilocr_backend.domain.entities.user import UserEntity
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.infrastructure.repositories.user_repository import SQLUserRepository
from tamilocr_backend.security.password import hash_password, verify_password
from tamilocr_backend.shared.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)

logger = get_logger(__name__)


class UserService:
    def __init__(self, user_repo: SQLUserRepository) -> None:
        self._user_repo = user_repo

    async def get_profile(self, user_id: str) -> UserResponse:
        user = await self._user_repo.get(user_id)
        if not user:
            raise NotFoundError(message='User not found')
        return self._user_to_response(user)

    async def update_profile(self, user_id: str, request: UpdateProfileRequest) -> UserResponse:
        user = await self._user_repo.get(user_id)
        if not user:
            raise NotFoundError(message='User not found')

        if request.email and request.email != user.email:
            existing = await self._user_repo.get_by_email(request.email)
            if existing:
                raise ConflictError(message='Email is already in use')
            user.email = request.email

        if request.display_name is not None:
            user.display_name = request.display_name

        user.updated_at = datetime.now(UTC)
        updated = await self._user_repo.update(user)
        logger.info('Profile updated', user_id=user_id)
        return self._user_to_response(updated)

    async def change_password(self, user_id: str, request: ChangePasswordRequest) -> None:
        user = await self._user_repo.get(user_id)
        if not user:
            raise NotFoundError(message='User not found')

        if not verify_password(request.current_password, user.hashed_password):
            raise ValidationError(message='Current password is incorrect')

        user.hashed_password = hash_password(request.new_password)
        user.updated_at = datetime.now(UTC)
        await self._user_repo.update(user)
        logger.info('Password changed', user_id=user_id)

    async def list_users(
        self,
        current_user_id: str,  # noqa: ARG002
        current_user_role: Role,
        offset: int = 0,
        limit: int = 20,
        role: str | None = None,
        is_active: bool | None = None,
    ) -> PaginatedUserResponse:
        if current_user_role != Role.ADMIN:
            raise ForbiddenError(message='Admin privileges required')

        filters: dict[str, Any] = {}
        if role:
            filters['role'] = role
        if is_active is not None:
            filters['is_active'] = is_active

        users, total = await self._user_repo.list(filters=filters, offset=offset, limit=limit)
        return PaginatedUserResponse(
            items=[self._user_to_list_item(u) for u in users],
            total=total,
            offset=offset,
            limit=limit,
        )

    async def get_user_by_id(self, current_user_role: Role, target_id: str) -> UserResponse:
        if current_user_role != Role.ADMIN:
            raise ForbiddenError(message='Admin privileges required')
        user = await self._user_repo.get(target_id)
        if not user:
            raise NotFoundError(message='User not found')
        return self._user_to_response(user)

    async def deactivate_user(self, current_user_role: Role, target_id: str) -> None:
        if current_user_role != Role.ADMIN:
            raise ForbiddenError(message='Admin privileges required')
        user = await self._user_repo.get(target_id)
        if not user:
            raise NotFoundError(message='User not found')
        user.is_active = False
        user.updated_at = datetime.now(UTC)
        await self._user_repo.update(user)
        logger.info('User deactivated', user_id=target_id)

    @staticmethod
    def _user_to_response(user: UserEntity) -> UserResponse:
        return UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            role=user.role.value if hasattr(user.role, 'value') else user.role,
            is_active=user.is_active,
            is_verified=user.is_verified,
            display_name=user.display_name,
            created_at=user.created_at,
        )

    @staticmethod
    def _user_to_list_item(user: UserEntity) -> UserListResponse:
        return UserListResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            role=user.role.value if hasattr(user.role, 'value') else user.role,
            is_active=user.is_active,
            is_verified=user.is_verified,
            display_name=user.display_name,
            created_at=user.created_at,
        )
