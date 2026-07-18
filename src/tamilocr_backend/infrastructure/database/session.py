# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    AsyncSessionTransaction,
    async_sessionmaker,
    create_async_engine,
)

from tamilocr_backend.config import Settings

engines: dict[str, object] = {}
session_makers: dict[str, object] = {}


async def init_database(settings: Settings) -> None:
    engine = create_async_engine(
        settings.database_url,
        echo=settings.debug,
        pool_size=20,
        max_overflow=10,
        pool_pre_ping=True,
    )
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
async def transaction(session: AsyncSession) -> AsyncIterator[AsyncSessionTransaction]:
    async with session.begin():
        yield session.begin()
