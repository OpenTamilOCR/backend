# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from tamilocr_backend.config.constants import SyncInterval


class ProviderError(Exception):
    def __init__(self, message: str, provider: str, source: str | None = None) -> None:
        self.provider = provider
        self.source = source
        super().__init__(message)


@dataclass
class FetchResult:
    source_type: str
    source_name: str
    source_url: str
    external_id: str
    title: str
    content: str
    content_type: str
    url: str
    author: str | None = None
    summary: str | None = None
    published_at: datetime | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)
    language: str = 'en'
    checksum: str | None = None


class BaseProvider(ABC):
    def __init__(self, name: str, rate_limit_per_minute: int = 30) -> None:
        self._name = name
        self._rate_limit_per_minute = rate_limit_per_minute

    @property
    def name(self) -> str:
        return self._name

    @abstractmethod
    async def fetch(self, source: str, **kwargs: Any) -> list[FetchResult]: ...

    @abstractmethod
    async def fetch_one(self, external_id: str, **kwargs: Any) -> FetchResult | None: ...

    @abstractmethod
    async def search(self, query: str, limit: int = 20, **kwargs: Any) -> list[FetchResult]: ...

    @abstractmethod
    async def validate_source(self, source: str) -> bool: ...

    @property
    def supported_sync_intervals(self) -> list[SyncInterval]:
        return [SyncInterval.HOURLY, SyncInterval.DAILY, SyncInterval.WEEKLY]
