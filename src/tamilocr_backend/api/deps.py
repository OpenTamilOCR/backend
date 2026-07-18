# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from collections.abc import AsyncGenerator

from fastapi import Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from tamilocr_backend.config import Settings, get_settings
from tamilocr_backend.config.constants import (
    PAGINATION_DEFAULT_PAGE_SIZE,
    PAGINATION_MAX_PAGE_SIZE,
    Role,
)
from tamilocr_backend.domain.value_objects.pagination import PaginationParams
from tamilocr_backend.infrastructure.database.session import get_session
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.infrastructure.storage.base import StorageBackend
from tamilocr_backend.security.jwt import JWTClaims, decode_token

logger = get_logger(__name__)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_session():
        yield session


def get_storage(settings: Settings = Depends(get_settings)) -> StorageBackend:
    from tamilocr_backend.config.constants import StorageBackend as StorageBackendType
    from tamilocr_backend.infrastructure.storage.local import LocalStorage
    from tamilocr_backend.infrastructure.storage.s3 import S3Storage

    if settings.storage_backend == StorageBackendType.S3:
        return S3Storage(
            bucket=settings.storage_s3_bucket,
            endpoint_url=settings.storage_s3_endpoint_url,
            access_key_id=settings.storage_s3_access_key_id,
            secret_access_key=settings.storage_s3_secret_access_key,
            region=settings.storage_s3_region,
        )
    return LocalStorage(settings.storage_local_path_resolved)


async def get_pagination_params(
    page_size: int = Query(default=PAGINATION_DEFAULT_PAGE_SIZE, ge=1, le=PAGINATION_MAX_PAGE_SIZE),
    cursor: str | None = Query(default=None),
    offset: int | None = Query(default=None, ge=0),
    sort: str | None = Query(default=None),
    fields: str | None = Query(default=None),
    q: str | None = Query(default=None),
) -> PaginationParams:
    return PaginationParams(
        page_size=page_size,
        cursor=cursor,
        offset=offset,
        sort=sort,
        fields=fields,
        q=q,
    )


async def get_current_user(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> JWTClaims:
    from tamilocr_backend.shared.exceptions import AuthenticationError, InvalidTokenError

    if not authorization:
        raise AuthenticationError(message='Missing Authorization header')

    scheme, _, token = authorization.partition(' ')
    if scheme.lower() != 'bearer':
        raise AuthenticationError(message='Invalid authorization scheme')

    try:
        claims = decode_token(token, settings)
        if claims.token_type != 'access':
            raise InvalidTokenError(detail='Invalid token type')
        return claims
    except Exception as e:
        raise InvalidTokenError(detail=str(e)) from e


async def get_optional_user(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> JWTClaims | None:
    if not authorization:
        return None
    try:
        return await get_current_user(authorization=f'Bearer {authorization}', settings=settings)
    except Exception:
        return None


def require_role(required_roles: list[Role]):
    async def role_checker(current_user: JWTClaims = Depends(get_current_user)) -> JWTClaims:
        from tamilocr_backend.shared.exceptions import ForbiddenError

        if current_user.role not in required_roles:
            raise ForbiddenError(
                message=f'Requires one of: {[r.value for r in required_roles]}',
            )
        return current_user

    return role_checker
