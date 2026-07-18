# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from abc import abstractmethod

from tamilocr_backend.domain.entities.content import (
    ContentCategoryEntity,
    ContentDocumentEntity,
    ContentVersionEntity,
)
from tamilocr_backend.domain.repositories.base import Repository


class ContentDocumentRepository(Repository[ContentDocumentEntity]):
    @abstractmethod
    async def get_by_slug(self, slug: str) -> ContentDocumentEntity | None: ...

    @abstractmethod
    async def list_published(
        self, content_type: str | None = None, category: str | None = None, offset: int = 0, limit: int = 20
    ) -> tuple[list[ContentDocumentEntity], int]: ...

    @abstractmethod
    async def search(self, query: str, offset: int = 0, limit: int = 20) -> tuple[list[ContentDocumentEntity], int]: ...


class ContentVersionRepository(Repository[ContentVersionEntity]):
    @abstractmethod
    async def list_by_document(self, document_id: str) -> list[ContentVersionEntity]: ...

    @abstractmethod
    async def get_latest(self, document_id: str) -> ContentVersionEntity | None: ...


class ContentCategoryRepository(Repository[ContentCategoryEntity]):
    @abstractmethod
    async def get_by_slug(self, slug: str) -> ContentCategoryEntity | None: ...

    @abstractmethod
    async def list_by_parent(self, parent_id: str | None = None) -> list[ContentCategoryEntity]: ...
