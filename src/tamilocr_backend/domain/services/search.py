# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class SearchDocument:
    id: str
    title: str
    content: str
    content_type: str
    url: str | None = None
    description: str | None = None
    tags: list[str] = field(default_factory=list)
    author: str | None = None
    published_at: datetime | None = None
    score: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class SearchQuery:
    q: str
    content_types: list[str] | None = None
    tags: list[str] | None = None
    author: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    offset: int = 0
    limit: int = 20
    sort: str = 'relevance'


@dataclass
class SearchResult:
    total: int
    items: list[SearchDocument]
    offset: int
    limit: int
    query: str


class SearchBackend(ABC):
    @abstractmethod
    async def index(self, document: SearchDocument) -> None: ...

    @abstractmethod
    async def bulk_index(self, documents: list[SearchDocument]) -> None: ...

    @abstractmethod
    async def search(self, query: SearchQuery) -> SearchResult: ...

    @abstractmethod
    async def delete(self, document_id: str) -> None: ...

    @abstractmethod
    async def clear_index(self, content_type: str | None = None) -> None: ...

    @abstractmethod
    async def health_check(self) -> bool: ...
