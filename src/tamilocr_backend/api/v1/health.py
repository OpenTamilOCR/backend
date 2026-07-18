# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import time

from fastapi import APIRouter, Depends
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import text

from tamilocr_backend.api.schemas.common import HealthSchema
from tamilocr_backend.config import Settings, get_settings
from tamilocr_backend.infrastructure.database.session import session_makers

router = APIRouter(tags=['health'])

_start_time = time.monotonic()



def setup_metrics(app):
    Instrumentator().instrument(app).expose(app, endpoint='/v1/metrics')


async def _check_db() -> str:
    maker = session_makers.get('default')
    if not maker:
        return 'not_initialized'
    try:
        async with maker() as session:
            await session.execute(text('SELECT 1'))
        return 'ok'
    except Exception:
        return 'unreachable'


async def _check_redis() -> str:
    from tamilocr_backend.infrastructure.cache.redis import get_redis_cache, is_redis_initialized

    if not is_redis_initialized():
        return 'not_initialized'
    try:
        cache = await get_redis_cache()
        await cache.ping()
        return 'ok'
    except Exception:
        return 'unreachable'


@router.get('/health', response_model=HealthSchema, summary='Health check')
async def health_check(settings: Settings = Depends(get_settings)) -> HealthSchema:
    uptime = time.monotonic() - _start_time
    return HealthSchema(
        status='healthy',
        version=settings.app_version,
        uptime_seconds=round(uptime, 2),
        database=await _check_db(),
        redis=await _check_redis(),
    )


@router.get('/ready', summary='Readiness check')
async def readiness_check() -> dict:
    db_status = await _check_db()
    redis_status = await _check_redis()
    all_ready = db_status == 'ok' and redis_status in ('ok', 'not_initialized')
    return {
        'status': 'ready' if all_ready else 'not_ready',
        'checks': {
            'database': db_status,
            'redis': redis_status,
        },
    }


@router.get('/live', summary='Liveness check')
async def liveness_check() -> dict:
    return {'status': 'alive'}
