# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from tamilocr_backend.api.errors import setup_error_handlers
from tamilocr_backend.api.middleware import setup_middleware
from tamilocr_backend.api.v1.health import setup_metrics
from tamilocr_backend.api.v1.router import router as v1_router
from tamilocr_backend.config import Settings, get_settings
from tamilocr_backend.infrastructure.logging.opentelemetry import setup_opentelemetry
from tamilocr_backend.infrastructure.logging.setup import setup_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is None:
        settings = get_settings()

    setup_logging(settings)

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
    setup_metrics(app)

    @app.on_event('startup')
    async def startup() -> None:
        from tamilocr_backend.api.analytics_buffer import analytics_buffer
        from tamilocr_backend.infrastructure.cache.redis import init_redis
        from tamilocr_backend.infrastructure.database.session import init_database
        from tamilocr_backend.infrastructure.event_bus import get_default_bus
        from tamilocr_backend.infrastructure.search import create_search_backend
        from tamilocr_backend.infrastructure.subscribers.audit_logger import register_audit_subscribers
        from tamilocr_backend.infrastructure.subscribers.search_indexer import register_search_subscribers

        await init_database(settings)
        await init_redis(settings)
        analytics_buffer.start()

        from typing import cast

        from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

        from tamilocr_backend.infrastructure.database.session import session_makers

        event_bus = get_default_bus()
        maker = cast(async_sessionmaker[AsyncSession], session_makers.get('default'))

        # Create a dedicated session for the search backend that persists across the app lifecycle.
        # This session is used only for search indexing subscriber events.
        search_session = maker()
        search_backend = create_search_backend(search_session)
        register_search_subscribers(event_bus, search_backend)

        # Audit subscribers create their own session per event via the session_maker
        register_audit_subscribers(event_bus, session_maker=maker)

    @app.on_event('shutdown')
    async def shutdown() -> None:
        from tamilocr_backend.api.analytics_buffer import analytics_buffer
        from tamilocr_backend.infrastructure.cache.redis import close_redis
        from tamilocr_backend.infrastructure.database.session import close_database

        await analytics_buffer.stop()
        await close_database()
        await close_redis()

    return app
