# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from sqlalchemy import func, select

from tamilocr_backend.config.constants import ContentStatus
from tamilocr_backend.domain.entities.content import (
    ContentCategoryEntity,
    ContentDocumentEntity,
    ContentVersionEntity,
)
from tamilocr_backend.domain.repositories.content_repository import (
    ContentCategoryRepository,
    ContentDocumentRepository,
    ContentVersionRepository,
)
from tamilocr_backend.infrastructure.database.models.content import (
    ContentCategoryModel,
    ContentDocumentModel,
    ContentVersionModel,
)
from tamilocr_backend.infrastructure.repositories.base import SQLBaseRepository


class SQLContentDocumentRepository(
    SQLBaseRepository[ContentDocumentEntity, ContentDocumentModel], ContentDocumentRepository
):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = ContentDocumentModel

    async def get_by_slug(self, slug: str) -> ContentDocumentEntity | None:
        result = await self.session.execute(select(ContentDocumentModel).where(ContentDocumentModel.slug == slug))
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    async def list_published(
        self, content_type: str | None = None, category: str | None = None, offset: int = 0, limit: int = 20
    ) -> tuple[list[ContentDocumentEntity], int]:
        query = select(ContentDocumentModel).where(ContentDocumentModel.status == ContentStatus.PUBLISHED.value)
        if content_type:
            query = query.where(ContentDocumentModel.content_type == content_type)
        if category:
            query = query.where(ContentDocumentModel.category == category)
        query = query.order_by(ContentDocumentModel.published_at.desc().nullslast())
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0
        result = await self.session.execute(query.offset(offset).limit(limit))
        models = result.scalars().all()
        return [self._from_model(m) for m in models], total

    async def search(self, query: str, offset: int = 0, limit: int = 20) -> tuple[list[ContentDocumentEntity], int]:
        stmt = (
            select(ContentDocumentModel)
            .where(func.lower(ContentDocumentModel.title).contains(query.lower()))
            .order_by(ContentDocumentModel.created_at.desc())
        )
        count_query = select(func.count()).select_from(stmt.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        models = result.scalars().all()
        return [self._from_model(m) for m in models], total

    def _from_model(self, model: ContentDocumentModel) -> ContentDocumentEntity:
        return ContentDocumentEntity(
            id=model.id,
            title=model.title,
            slug=model.slug,
            content_type=model.content_type,
            status=model.status,
            body=model.body,
            body_format=model.body_format,
            excerpt=model.excerpt,
            author_id=model.author_id,
            category=model.category,
            tags=model.tags,
            is_featured=model.is_featured,
            allow_comments=model.allow_comments,
            meta_title=model.meta_title,
            meta_description=model.meta_description,
            cover_image_url=model.cover_image_url,
            published_at=model.published_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class SQLContentVersionRepository(
    SQLBaseRepository[ContentVersionEntity, ContentVersionModel], ContentVersionRepository
):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = ContentVersionModel

    async def list_by_document(self, document_id: str) -> list[ContentVersionEntity]:
        result = await self.session.execute(
            select(ContentVersionModel)
            .where(ContentVersionModel.document_id == document_id)
            .order_by(ContentVersionModel.version.desc())
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    async def get_latest(self, document_id: str) -> ContentVersionEntity | None:
        result = await self.session.execute(
            select(ContentVersionModel)
            .where(ContentVersionModel.document_id == document_id)
            .order_by(ContentVersionModel.version.desc())
            .limit(1)
        )
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    def _from_model(self, model: ContentVersionModel) -> ContentVersionEntity:
        return ContentVersionEntity(
            id=model.id,
            document_id=model.document_id,
            version=model.version,
            title=model.title,
            body=model.body,
            change_summary=model.change_summary,
            author_id=model.author_id,
            created_at=model.created_at,
        )


class SQLContentCategoryRepository(
    SQLBaseRepository[ContentCategoryEntity, ContentCategoryModel], ContentCategoryRepository
):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = ContentCategoryModel

    async def get_by_slug(self, slug: str) -> ContentCategoryEntity | None:
        result = await self.session.execute(select(ContentCategoryModel).where(ContentCategoryModel.slug == slug))
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    async def list_by_parent(self, parent_id: str | None = None) -> list[ContentCategoryEntity]:
        if parent_id is None:
            result = await self.session.execute(
                select(ContentCategoryModel)
                .where(ContentCategoryModel.parent_id is None)
                .order_by(ContentCategoryModel.sort_order)
            )
        else:
            result = await self.session.execute(
                select(ContentCategoryModel)
                .where(ContentCategoryModel.parent_id == parent_id)
                .order_by(ContentCategoryModel.sort_order)
            )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    def _from_model(self, model: ContentCategoryModel) -> ContentCategoryEntity:
        return ContentCategoryEntity(
            id=model.id,
            name=model.name,
            slug=model.slug,
            description=model.description,
            parent_id=model.parent_id,
            sort_order=model.sort_order,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
