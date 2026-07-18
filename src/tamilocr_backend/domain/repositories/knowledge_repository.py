# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from abc import abstractmethod

from tamilocr_backend.domain.entities.knowledge import (
    KnowledgeArticleEntity,
    KnowledgeSourceEntity,
    KnowledgeVersionEntity,
)
from tamilocr_backend.domain.repositories.base import Repository


class KnowledgeSourceRepository(Repository[KnowledgeSourceEntity]):
    @abstractmethod
    async def get_by_url(self, url: str) -> KnowledgeSourceEntity | None: ...

    @abstractmethod
    async def list_by_provider(self, provider: str) -> list[KnowledgeSourceEntity]: ...

    @abstractmethod
    async def list_due_for_sync(self, interval_seconds: int) -> list[KnowledgeSourceEntity]: ...


class KnowledgeArticleRepository(Repository[KnowledgeArticleEntity]):
    @abstractmethod
    async def get_by_external_id(self, source_id: str, external_id: str) -> KnowledgeArticleEntity | None: ...

    @abstractmethod
    async def list_by_source(
        self, source_id: str, offset: int = 0, limit: int = 20
    ) -> tuple[list[KnowledgeArticleEntity], int]: ...

    @abstractmethod
    async def search(
        self, query: str, tags: list[str] | None = None, offset: int = 0, limit: int = 20
    ) -> tuple[list[KnowledgeArticleEntity], int]: ...


class KnowledgeVersionRepository(Repository[KnowledgeVersionEntity]):
    @abstractmethod
    async def list_by_article(self, article_id: str) -> list[KnowledgeVersionEntity]: ...

    @abstractmethod
    async def get_latest(self, article_id: str) -> KnowledgeVersionEntity | None: ...
