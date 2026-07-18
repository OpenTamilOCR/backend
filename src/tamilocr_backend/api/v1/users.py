# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from tamilocr_backend.api.dependencies import (
    get_current_admin_user,
    get_current_user,
    get_user_service,
)
from tamilocr_backend.application.auth.schemas import UserResponse
from tamilocr_backend.application.user.schemas import (
    ChangePasswordRequest,
    PaginatedUserResponse,
    UpdateProfileRequest,
)
from tamilocr_backend.application.user.service import UserService
from tamilocr_backend.domain.entities.user import UserEntity

router = APIRouter(prefix='/users', tags=['users'])


@router.get('/me', response_model=UserResponse, description='Get the current user profile.')
async def get_my_profile(
    current_user: UserEntity = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
) -> UserResponse:
    return await user_service.get_profile(current_user.id)


@router.put('/me', response_model=UserResponse, description='Update display name or other profile fields.')
async def update_my_profile(
    request: UpdateProfileRequest,
    current_user: UserEntity = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
) -> UserResponse:
    return await user_service.update_profile(current_user.id, request)


@router.post(
    '/me/password',
    status_code=status.HTTP_204_NO_CONTENT,
    description='Change the current user password (requires current password).',
)
async def change_my_password(
    request: ChangePasswordRequest,
    current_user: UserEntity = Depends(get_current_user),
    user_service: UserService = Depends(get_user_service),
) -> None:
    await user_service.change_password(current_user.id, request)


@router.get(
    '',
    response_model=PaginatedUserResponse,
    description='List all users (admin only). Supports filtering by role and active status.',
)
async def list_users(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    role: str | None = None,
    is_active: bool | None = None,
    current_user: UserEntity = Depends(get_current_admin_user),
    user_service: UserService = Depends(get_user_service),
) -> PaginatedUserResponse:
    return await user_service.list_users(
        current_user_id=current_user.id,
        current_user_role=current_user.role,
        offset=offset,
        limit=limit,
        role=role,
        is_active=is_active,
    )


@router.get('/{user_id}', response_model=UserResponse, description='Get a specific user by ID (admin only).')
async def get_user(
    user_id: str,
    current_user: UserEntity = Depends(get_current_admin_user),
    user_service: UserService = Depends(get_user_service),
) -> UserResponse:
    return await user_service.get_user_by_id(current_user.role, user_id)


@router.post(
    '/{user_id}/deactivate',
    status_code=status.HTTP_204_NO_CONTENT,
    description='Deactivate a user account (admin only).',
)
async def deactivate_user(
    user_id: str,
    current_user: UserEntity = Depends(get_current_admin_user),
    user_service: UserService = Depends(get_user_service),
) -> None:
    await user_service.deactivate_user(current_user.role, user_id)
