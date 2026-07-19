from __future__ import annotations

import asyncio

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from tamilocr_backend.api.errors import setup_error_handlers
from tamilocr_backend.api.middleware import setup_middleware
from tamilocr_backend.api.v1.health import (
    application_startup_timestamp,
    setup_metrics,
)
from tamilocr_backend.api.v1.router import router as v1_router
from tamilocr_backend.config import Settings, get_settings
from tamilocr_backend.infrastructure.logging.opentelemetry import setup_opentelemetry
from tamilocr_backend.infrastructure.logging.setup import get_logger, setup_logging

logger = get_logger(__name__)
_SHUTDOWN_TIMEOUT = 30


def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is None:
        settings = get_settings()

    setup_logging(settings)

    logger.info(
        'Application starting',
        version=settings.app_version,
        environment=settings.environment.value,
        debug=settings.debug,
    )

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description='Backend services for the TamilOCR ecosystem',
        docs_url='/docs' if settings.is_development else None,
        redoc_url='/redoc' if settings.is_development else None,
        openapi_url='/openapi.json' if settings.is_development else None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.api_cors_origins,
        allow_credentials=True,
        allow_methods=['*'],
        allow_headers=['*'],
    )

    app.include_router(v1_router)

    setup_middleware(app)
    setup_error_handlers(app)
    setup_opentelemetry(app, settings)
    setup_metrics(app, settings)

    @app.on_event('startup')
    async def startup() -> None:
        import time

        from tamilocr_backend.api.analytics_buffer import analytics_buffer
        from tamilocr_backend.infrastructure.cache.redis import init_redis
        from tamilocr_backend.infrastructure.database.session import init_database
        from tamilocr_backend.infrastructure.event_bus import get_default_bus
        from tamilocr_backend.infrastructure.search import create_search_backend
        from tamilocr_backend.infrastructure.subscribers.audit_logger import (
            register_audit_subscribers,
        )
        from tamilocr_backend.infrastructure.subscribers.search_indexer import (
            register_search_subscribers,
        )

        startup_start = time.monotonic()

        try:
            await init_database(settings)
            logger.info('Database initialized')
        except Exception as e:
            logger.error('Database initialization failed', error=str(e))
            raise

        try:
            await init_redis(settings)
            logger.info('Redis initialized')
        except Exception as e:
            logger.error('Redis initialization failed', error=str(e))
            raise

        analytics_buffer.start()
        logger.info('Analytics buffer started')

        from typing import cast

        from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

        from tamilocr_backend.infrastructure.database.session import session_makers

        event_bus = get_default_bus()
        maker = cast(
            async_sessionmaker[AsyncSession] | None,
            session_makers.get('default'),
        )

        if maker is not None:
            search_session = maker()
            search_backend = create_search_backend(search_session, settings=settings)
            register_search_subscribers(event_bus, search_backend)
            logger.info('Search subscribers registered')

            register_audit_subscribers(event_bus, session_maker=maker)
            logger.info('Audit subscribers registered')

        application_startup_timestamp.set_to_current_time()

        startup_duration = round((time.monotonic() - startup_start) * 1000, 2)
        logger.info(
            'Application startup complete',
            duration_ms=startup_duration,
            version=settings.app_version,
            environment=settings.environment.value,
        )

    @app.on_event('shutdown')
    async def shutdown() -> None:
        from tamilocr_backend.api.analytics_buffer import analytics_buffer
        from tamilocr_backend.infrastructure.cache.redis import close_redis
        from tamilocr_backend.infrastructure.database.session import close_database

        logger.info('Application shutting down')

        try:
            await asyncio.wait_for(analytics_buffer.stop(), timeout=5)
            logger.info('Analytics buffer stopped')
        except TimeoutError:
            logger.warning('Analytics buffer stop timed out')
        except Exception as e:
            logger.error('Analytics buffer stop failed', error=str(e))

        try:
            await asyncio.wait_for(close_database(), timeout=_SHUTDOWN_TIMEOUT)
            logger.info('Database connections closed')
        except TimeoutError:
            logger.warning('Database close timed out')
        except Exception as e:
            logger.error('Database close failed', error=str(e))

        try:
            await asyncio.wait_for(close_redis(), timeout=5)
            logger.info('Redis connections closed')
        except TimeoutError:
            logger.warning('Redis close timed out')
        except Exception as e:
            logger.error('Redis close failed', error=str(e))

        logger.info('Application shutdown complete')

    return app
