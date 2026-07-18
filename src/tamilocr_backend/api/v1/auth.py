# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from tamilocr_backend.api.dependencies import get_auth_service, get_current_user
from tamilocr_backend.application.auth.schemas import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from tamilocr_backend.application.auth.service import AuthService
from tamilocr_backend.domain.entities.user import UserEntity

router = APIRouter(prefix='/auth', tags=['authentication'])


@router.post(
    '/register',
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    description='Create a new user account and return access/refresh tokens.',
)
async def register(
    request: RegisterRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    return await auth_service.register(request)


@router.post(
    '/login', response_model=TokenResponse, description='Authenticate with username/password and receive tokens.'
)
async def login(
    request: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    return await auth_service.login(request)


@router.post(
    '/refresh', response_model=TokenResponse, description='Obtain a new access token using a valid refresh token.'
)
async def refresh(
    request: RefreshRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    return await auth_service.refresh(request.refresh_token)


@router.post(
    '/logout', status_code=status.HTTP_204_NO_CONTENT, description='Invalidate a refresh token to end the session.'
)
async def logout(
    request: RefreshRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> None:
    await auth_service.logout(request.refresh_token)


@router.get('/me', response_model=UserResponse, description='Get the currently authenticated user profile.')
async def me(
    current_user: UserEntity = Depends(get_current_user),
) -> UserResponse:
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        role=current_user.role.value if hasattr(current_user.role, 'value') else current_user.role,
        is_active=current_user.is_active,
        is_verified=current_user.is_verified,
        display_name=current_user.display_name,
        created_at=current_user.created_at,
    )
