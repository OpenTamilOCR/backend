# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import asyncio
import inspect
from collections import defaultdict

from tamilocr_backend.domain.services.event_bus import DomainEvent, EventBus, EventHandler
from tamilocr_backend.infrastructure.logging.setup import get_logger

logger = get_logger(__name__)


_default_bus: InMemoryEventBus | None = None


def get_default_bus() -> InMemoryEventBus:
    global _default_bus
    if _default_bus is None:
        _default_bus = InMemoryEventBus()
    return _default_bus


class InMemoryEventBus(EventBus):
    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)

    def publish(self, event: DomainEvent) -> None:
        if not event.event_type:
            event.event_type = type(event).__name__
        handlers = self._handlers.get(event.event_type, [])
        for handler in handlers:
            try:
                result = handler(event)
                if inspect.isawaitable(result):
                    task = asyncio.ensure_future(result)
                    task.add_done_callback(
                        lambda t, et=event.event_type: (
                            logger.exception(
                                'Async event handler failed',
                                event_type=et,
                                error=str(t.exception()),
                            )
                            if t.exception()
                            else None
                        )
                    )
            except Exception:
                logger.exception('Event handler failed', event_type=event.event_type)

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        self._handlers[event_type].append(handler)

    def unsubscribe(self, event_type: str, handler: EventHandler) -> None:
        handlers = self._handlers.get(event_type, [])
        if handler in handlers:
            self._handlers[event_type].remove(handler)

    @property
    def handler_count(self) -> int:
        return sum(len(h) for h in self._handlers.values())
