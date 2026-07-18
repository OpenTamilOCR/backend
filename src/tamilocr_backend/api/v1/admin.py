# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, Depends

from tamilocr_backend.api.dependencies import get_current_admin_user
from tamilocr_backend.config import Settings, get_settings
from tamilocr_backend.domain.entities.user import UserEntity

router = APIRouter(prefix='/admin', tags=['administration'])


@router.get('/system/health', description='Get overall system health status (admin only).')
async def system_health(
    _current_user: UserEntity = Depends(get_current_admin_user),
) -> dict:
    return {'status': 'healthy', 'service': 'admin'}


@router.get('/system/config', description='Get non-sensitive system configuration (admin only).')
async def system_config(
    _current_user: UserEntity = Depends(get_current_admin_user),
    settings: Settings = Depends(get_settings),
) -> dict:
    return {
        'app_name': settings.app_name,
        'app_version': settings.app_version,
        'environment': settings.environment,
        'debug': settings.debug,
    }
