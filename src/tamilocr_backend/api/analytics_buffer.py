# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

import asyncio
from typing import TYPE_CHECKING

from tamilocr_backend.domain.entities.analytics import AnalyticsEventEntity
from tamilocr_backend.infrastructure.database.session import session_makers
from tamilocr_backend.infrastructure.logging.setup import get_logger

if TYPE_CHECKING:
    pass

logger = get_logger(__name__)


class AnalyticsBuffer:
    def __init__(self, batch_size: int = 50, flush_interval: float = 5.0) -> None:
        self.queue: asyncio.Queue[AnalyticsEventEntity] = asyncio.Queue(maxsize=10000)
        self.batch_size = batch_size
        self.flush_interval = flush_interval
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        self._task = asyncio.create_task(self._worker())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    def add(self, event: AnalyticsEventEntity) -> None:
        try:
            self.queue.put_nowait(event)
        except asyncio.QueueFull:
            logger.warning('Analytics buffer full, dropping event', event_id=event.id)

    async def _worker(self) -> None:
        while True:
            batch: list[AnalyticsEventEntity] = []
            try:
                first = await asyncio.wait_for(self.queue.get(), timeout=self.flush_interval)
                batch.append(first)

                while len(batch) < self.batch_size:
                    try:
                        item = self.queue.get_nowait()
                        batch.append(item)
                    except asyncio.QueueEmpty:
                        break
            except TimeoutError:
                pass
            except asyncio.CancelledError:
                # Flush whatever is left before exiting
                while not self.queue.empty():
                    batch.append(self.queue.get_nowait())
                if batch:
                    await self._flush(batch)
                raise

            if batch:
                await self._flush(batch)

    async def _flush(self, batch: list[AnalyticsEventEntity]) -> None:
        try:
            maker = session_makers.get('default')
            if not maker:
                return
            from tamilocr_backend.infrastructure.repositories.analytics_repository import (
                SQLAnalyticsEventRepository,
            )

            async with maker() as session:
                repo = SQLAnalyticsEventRepository(session)
                for event in batch:
                    await repo.create(event)
                await session.commit()
        except Exception:
            logger.warning('Analytics batch flush failed', batch_size=len(batch), exc_info=True)


analytics_buffer = AnalyticsBuffer()
