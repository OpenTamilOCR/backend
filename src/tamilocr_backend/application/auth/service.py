# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tamilocr_backend.infrastructure.cache.redis import RedisCache

from tamilocr_backend.application.auth.schemas import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from tamilocr_backend.config import Settings
from tamilocr_backend.config.constants import Role
from tamilocr_backend.domain.entities.user import UserEntity
from tamilocr_backend.domain.repositories.user_repository import UserRepository
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.security.jwt import (
    create_access_token,
    create_refresh_token,
    decode_token,
)
from tamilocr_backend.security.password import hash_password, verify_password
from tamilocr_backend.shared.exceptions import (
    AuthenticationError,
    ConflictError,
    InvalidTokenError,
    NotFoundError,
)

logger = get_logger(__name__)


# Redis key prefix for blacklisted refresh tokens
_BLACKLIST_PREFIX = 'token:blacklist:'


class AuthService:
    def __init__(
        self,
        user_repo: UserRepository,
        settings: Settings,
        cache: RedisCache | None = None,
    ) -> None:
        self._user_repo = user_repo
        self._settings = settings
        self._cache = cache

    async def register(self, request: RegisterRequest) -> TokenResponse:
        existing_username = await self._user_repo.get_by_username(request.username)
        if existing_username:
            raise ConflictError(message=f'Username "{request.username}" is already taken')

        existing_email = await self._user_repo.get_by_email(request.email)
        if existing_email:
            raise ConflictError(message=f'Email "{request.email}" is already registered')

        user = UserEntity(
            username=request.username,
            email=request.email,
            hashed_password=hash_password(request.password),
            role=Role.USER,
            is_active=True,
            is_verified=False,
            display_name=request.display_name or request.username,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        created = await self._user_repo.create(user)

        access = create_access_token(
            subject=created.id,
            role=created.role,
            settings=self._settings,
        )
        refresh = create_refresh_token(
            subject=created.id,
            role=created.role,
            settings=self._settings,
        )
        logger.info('User registered', user_id=created.id, username=created.username)
        return TokenResponse(
            access_token=access,
            refresh_token=refresh,
            expires_in=self._settings.jwt_expiration_minutes * 60,
        )

    async def login(self, request: LoginRequest) -> TokenResponse:
        user = await self._user_repo.get_by_username(request.username)
        if not user:
            raise AuthenticationError(message='Invalid username or password')

        if not verify_password(request.password, user.hashed_password):
            raise AuthenticationError(message='Invalid username or password')

        if not user.is_active:
            raise AuthenticationError(message='Account is deactivated')

        access = create_access_token(
            subject=user.id,
            role=user.role,
            settings=self._settings,
        )
        refresh = create_refresh_token(
            subject=user.id,
            role=user.role,
            settings=self._settings,
        )
        logger.info('User logged in', user_id=user.id, username=user.username)
        return TokenResponse(
            access_token=access,
            refresh_token=refresh,
            expires_in=self._settings.jwt_expiration_minutes * 60,
        )

    async def refresh(self, refresh_token: str) -> TokenResponse:
        if self._cache and await self._cache.exists(f'{_BLACKLIST_PREFIX}{refresh_token}'):
            raise InvalidTokenError(detail='Token has been revoked')

        try:
            claims = decode_token(refresh_token, self._settings)
        except Exception as e:
            raise InvalidTokenError(detail=str(e)) from e

        if claims.token_type != 'refresh':
            raise InvalidTokenError(detail='Invalid token type')

        user = await self._user_repo.get(claims.sub)
        if not user:
            raise NotFoundError(message='User not found')
        if not user.is_active:
            raise AuthenticationError(message='Account is deactivated')

        # Rotate: blacklist the old refresh token before issuing a new one
        if self._cache:
            ttl = self._settings.jwt_refresh_expiration_days * 86400
            await self._cache.set(f'{_BLACKLIST_PREFIX}{refresh_token}', True, ttl=ttl)

        access = create_access_token(
            subject=user.id,
            role=user.role,
            settings=self._settings,
        )
        new_refresh = create_refresh_token(
            subject=user.id,
            role=user.role,
            settings=self._settings,
        )
        return TokenResponse(
            access_token=access,
            refresh_token=new_refresh,
            expires_in=self._settings.jwt_expiration_minutes * 60,
        )

    async def logout(self, refresh_token: str) -> None:
        if self._cache:
            ttl = self._settings.jwt_refresh_expiration_days * 86400  # seconds
            await self._cache.set(f'{_BLACKLIST_PREFIX}{refresh_token}', True, ttl=ttl)
        logger.info('User logged out')

    async def get_current_user(self, user_id: str) -> UserResponse:
        user = await self._user_repo.get(user_id)
        if not user:
            raise NotFoundError(message='User not found')
        return self._user_to_response(user)

    def _user_to_response(self, user: UserEntity) -> UserResponse:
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
