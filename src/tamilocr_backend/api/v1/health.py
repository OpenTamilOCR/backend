from __future__ import annotations

import time

from fastapi import APIRouter, Depends
from prometheus_client import Counter, Gauge, Histogram
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import text

from tamilocr_backend.api.schemas.common import HealthSchema
from tamilocr_backend.config import Settings, get_settings
from tamilocr_backend.infrastructure.database.session import session_makers
from tamilocr_backend.infrastructure.logging.setup import get_logger

logger = get_logger(__name__)
router = APIRouter(tags=['health'])

_start_time = time.monotonic()

# --- Custom Prometheus Metrics ---

http_requests_total = Counter(
    'tamilocr_http_requests_total',
    'Total HTTP requests',
    ['method', 'path', 'status'],
)

http_request_duration_seconds = Histogram(
    'tamilocr_http_request_duration_seconds',
    'HTTP request duration in seconds',
    ['method', 'path'],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)

ocr_jobs_total = Counter(
    'tamilocr_ocr_jobs_total',
    'Total OCR jobs processed',
    ['status'],
)

ocr_job_duration_seconds = Histogram(
    'tamilocr_ocr_job_duration_seconds',
    'OCR job duration in seconds',
    ['engine'],
    buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0),
)

worker_tasks_total = Counter(
    'tamilocr_worker_tasks_total',
    'Total Celery worker tasks',
    ['task_name', 'status'],
)

worker_tasks_active = Gauge(
    'tamilocr_worker_tasks_active',
    'Currently active Celery worker tasks',
    ['task_name'],
)

db_pool_size = Gauge(
    'tamilocr_db_pool_size',
    'Database connection pool size',
)

db_pool_overflow = Gauge(
    'tamilocr_db_pool_overflow',
    'Database connection pool overflow',
)

redis_connected_clients = Gauge(
    'tamilocr_redis_connected_clients',
    'Redis connected clients',
)

queue_depth = Gauge(
    'tamilocr_queue_depth',
    'Celery queue depth',
    ['queue'],
)

storage_operations_total = Counter(
    'tamilocr_storage_operations_total',
    'Total storage operations',
    ['operation', 'backend'],
)

search_operations_total = Counter(
    'tamilocr_search_operations_total',
    'Total search operations',
    ['operation'],
)

application_uptime_seconds = Gauge(
    'tamilocr_application_uptime_seconds',
    'Application uptime in seconds',
)

application_startup_timestamp = Gauge(
    'tamilocr_application_startup_timestamp',
    'Application startup Unix timestamp',
)


def setup_metrics(app, settings: Settings):
    Instrumentator().instrument(app).expose(app, endpoint=settings.metrics_endpoint)


async def _check_db() -> dict:
    from typing import cast

    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

    maker = cast(async_sessionmaker[AsyncSession] | None, session_makers.get('default'))
    if not maker:
        return {'status': 'not_initialized', 'latency_ms': None, 'pool_size': None}
    try:
        start = time.monotonic()
        async with maker() as session:
            await session.execute(text('SELECT 1'))
        latency = round((time.monotonic() - start) * 1000, 2)
        return {'status': 'ok', 'latency_ms': latency, 'pool_size': None}
    except Exception as e:
        return {'status': 'unreachable', 'latency_ms': None, 'error': str(e)}


async def _check_redis() -> dict:
    from tamilocr_backend.infrastructure.cache.redis import get_redis_cache, is_redis_initialized

    if not is_redis_initialized():
        return {'status': 'not_initialized', 'latency_ms': None}
    try:
        start = time.monotonic()
        cache = await get_redis_cache()
        await cache.ping()
        latency = round((time.monotonic() - start) * 1000, 2)
        return {'status': 'ok', 'latency_ms': latency}
    except Exception as e:
        return {'status': 'unreachable', 'latency_ms': None, 'error': str(e)}


async def _check_storage(settings: Settings) -> dict:
    try:
        from tamilocr_backend.infrastructure.storage import create_storage_backend

        backend = create_storage_backend(settings)
        start = time.monotonic()
        test_path = '.health_check_tmp'
        await backend.store(test_path, b'ok')
        exists = await backend.exists(test_path)
        await backend.delete(test_path)
        latency = round((time.monotonic() - start) * 1000, 2)
        return {
            'status': 'ok' if exists else 'degraded',
            'backend': str(settings.storage_backend),
            'latency_ms': latency,
        }
    except Exception as e:
        return {'status': 'unreachable', 'backend': str(settings.storage_backend), 'error': str(e)}


async def _check_celery_worker() -> dict:
    try:
        from tamilocr_backend.workers.celery_app import celery_app

        inspector = celery_app.control.inspect()
        stats = inspector.stats()
        if stats is None:
            return {'status': 'no_workers', 'active_workers': 0}
        return {'status': 'ok', 'active_workers': len(stats)}
    except Exception as e:
        return {'status': 'unreachable', 'error': str(e)}


async def _check_celery_beat() -> dict:
    try:
        from tamilocr_backend.workers.celery_app import celery_app

        inspector = celery_app.control.inspect()
        scheduled = inspector.scheduled()
        if scheduled is None:
            return {'status': 'no_beat', 'scheduled_tasks': 0}
        total = sum(len(tasks) for tasks in scheduled.values())
        return {'status': 'ok', 'scheduled_tasks': total}
    except Exception as e:
        return {'status': 'unreachable', 'error': str(e)}


async def _check_search() -> dict:
    try:
        from typing import cast

        from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

        from tamilocr_backend.infrastructure.search import create_search_backend

        maker = cast(async_sessionmaker[AsyncSession] | None, session_makers.get('default'))
        if not maker:
            return {'status': 'not_initialized'}
        async with maker() as session:
            backend = create_search_backend(session, None)
            start = time.monotonic()
            healthy = await backend.health_check()
            latency = round((time.monotonic() - start) * 1000, 2)
            return {'status': 'ok' if healthy else 'degraded', 'latency_ms': latency}
    except Exception as e:
        return {'status': 'unreachable', 'error': str(e)}


@router.get('/health', response_model=HealthSchema, summary='Health check')
async def health_check(settings: Settings = Depends(get_settings)) -> HealthSchema:
    uptime = time.monotonic() - _start_time
    application_uptime_seconds.set(uptime)

    db = await _check_db()
    redis = await _check_redis()
    storage = await _check_storage(settings)
    celery_worker = await _check_celery_worker()
    celery_beat = await _check_celery_beat()
    search = await _check_search()

    all_ok = (
        db['status'] == 'ok'
        and redis['status'] == 'ok'
        and storage['status'] == 'ok'
        and celery_worker['status'] in ('ok', 'no_workers')
        and celery_beat['status'] in ('ok', 'no_beat')
        and search['status'] in ('ok', 'not_initialized')
    )

    return HealthSchema(
        status='healthy' if all_ok else 'degraded',
        version=settings.app_version,
        uptime_seconds=round(uptime, 2),
        database=db['status'],
        redis=redis['status'],
        storage=storage['status'],
        celery_worker=celery_worker['status'],
        celery_beat=celery_beat['status'],
        search=search['status'],
    )


@router.get('/ready', summary='Readiness check')
async def readiness_check(settings: Settings = Depends(get_settings)) -> dict:
    db = await _check_db()
    redis = await _check_redis()
    storage = await _check_storage(settings)

    checks = {
        'database': db,
        'redis': redis,
        'storage': storage,
    }

    all_ready = (
        db['status'] == 'ok'
        and redis['status'] == 'ok'
        and storage['status'] == 'ok'
    )

    return {
        'status': 'ready' if all_ready else 'not_ready',
        'checks': checks,
    }


@router.get('/live', summary='Liveness check')
async def liveness_check() -> dict:
    uptime = time.monotonic() - _start_time
    return {
        'status': 'alive',
        'uptime_seconds': round(uptime, 2),
    }
