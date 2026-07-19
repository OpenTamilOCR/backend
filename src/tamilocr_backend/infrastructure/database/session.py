from __future__ import annotations

import logging
from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from tenacity import (
    after_log,
    before_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from tamilocr_backend.config import Settings

_db_logger = logging.getLogger('tamilocr_backend.infrastructure.database.session')

engines: dict[str, object] = {}
session_makers: dict[str, async_sessionmaker[AsyncSession] | object] = {}


@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    before=before_log(_db_logger, logging.INFO),
    after=after_log(_db_logger, logging.WARNING),
    retry=retry_if_exception_type(Exception),
)
async def init_database(settings: Settings) -> None:
    connect_args = {}
    if settings.database_url.startswith('postgresql'):
        connect_args['timeout'] = settings.database_connect_timeout
        connect_args['ssl'] = settings.database_ssl_mode

    engine = create_async_engine(
        settings.database_url,
        echo=settings.debug,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_pre_ping=settings.database_pool_pre_ping,
        pool_timeout=settings.database_pool_timeout,
        pool_recycle=settings.database_pool_recycle,
        connect_args=connect_args,
    )

    async with engine.connect() as conn:
        await conn.execute(text('SELECT 1'))

    engines['default'] = engine
    session_makers['default'] = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )


async def close_database() -> None:
    for engine in engines.values():
        await engine.dispose()
    engines.clear()
    session_makers.clear()


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    maker = session_makers.get('default')
    if maker is None:
        raise RuntimeError('Database not initialized. Call init_database() first.')
    async with maker() as session:
        yield session


@asynccontextmanager
async def transaction(session: AsyncSession) -> AsyncIterator[AsyncSession]:
    async with session.begin():
        yield session
