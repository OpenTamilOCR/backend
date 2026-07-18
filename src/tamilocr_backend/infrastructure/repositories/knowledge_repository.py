# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, or_, select

from tamilocr_backend.domain.entities.knowledge import (
    KnowledgeArticleEntity,
    KnowledgeSourceEntity,
    KnowledgeVersionEntity,
)
from tamilocr_backend.domain.repositories.knowledge_repository import (
    KnowledgeArticleRepository,
    KnowledgeSourceRepository,
    KnowledgeVersionRepository,
)
from tamilocr_backend.infrastructure.database.models.knowledge import (
    KnowledgeArticleModel,
    KnowledgeSourceModel,
    KnowledgeVersionModel,
)
from tamilocr_backend.infrastructure.repositories.base import SQLBaseRepository


class SQLKnowledgeSourceRepository(
    SQLBaseRepository[KnowledgeSourceEntity, KnowledgeSourceModel], KnowledgeSourceRepository
):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = KnowledgeSourceModel

    async def get_by_url(self, url: str) -> KnowledgeSourceEntity | None:
        result = await self.session.execute(select(KnowledgeSourceModel).where(KnowledgeSourceModel.url == url))
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    async def list_by_provider(self, provider: str) -> list[KnowledgeSourceEntity]:
        result = await self.session.execute(
            select(KnowledgeSourceModel)
            .where(KnowledgeSourceModel.provider == provider)
            .order_by(KnowledgeSourceModel.created_at.desc())
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    async def list_due_for_sync(self, interval_seconds: int) -> list[KnowledgeSourceEntity]:
        threshold = datetime.now(UTC) - timedelta(seconds=interval_seconds)
        result = await self.session.execute(
            select(KnowledgeSourceModel).where(
                KnowledgeSourceModel.is_active,
                or_(
                    KnowledgeSourceModel.last_sync_at is None,
                    KnowledgeSourceModel.last_sync_at < threshold,
                ),
            )
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    def _from_model(self, model: KnowledgeSourceModel) -> KnowledgeSourceEntity:
        return KnowledgeSourceEntity(
            id=model.id,
            name=model.name,
            source_type=model.source_type,
            url=model.url,
            provider=model.provider,
            is_active=model.is_active,
            sync_interval=model.sync_interval,
            last_sync_at=model.last_sync_at,
            last_sync_status=model.last_sync_status,
            error_message=model.error_message,
            owner_id=model.owner_id,
            config=model.config,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class SQLKnowledgeArticleRepository(
    SQLBaseRepository[KnowledgeArticleEntity, KnowledgeArticleModel], KnowledgeArticleRepository
):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = KnowledgeArticleModel

    async def get_by_external_id(self, source_id: str, external_id: str) -> KnowledgeArticleEntity | None:
        result = await self.session.execute(
            select(KnowledgeArticleModel).where(
                KnowledgeArticleModel.source_id == source_id,
                KnowledgeArticleModel.external_id == external_id,
            )
        )
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    async def list_by_source(
        self, source_id: str, offset: int = 0, limit: int = 20
    ) -> tuple[list[KnowledgeArticleEntity], int]:
        query = (
            select(KnowledgeArticleModel)
            .where(KnowledgeArticleModel.source_id == source_id)
            .order_by(KnowledgeArticleModel.created_at.desc())
        )
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0
        result = await self.session.execute(query.offset(offset).limit(limit))
        models = result.scalars().all()
        return [self._from_model(m) for m in models], total

    async def search(
        self, query: str, tags: list[str] | None = None, offset: int = 0, limit: int = 20
    ) -> tuple[list[KnowledgeArticleEntity], int]:
        stmt = select(KnowledgeArticleModel).where(
            or_(
                func.lower(KnowledgeArticleModel.title).contains(query.lower()),
                func.lower(KnowledgeArticleModel.content).contains(query.lower()),
            )
        )
        if tags:
            stmt = stmt.where(KnowledgeArticleModel.tags.overlap(tags))
        stmt = stmt.order_by(KnowledgeArticleModel.created_at.desc())
        count_query = select(func.count()).select_from(stmt.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0
        result = await self.session.execute(stmt.offset(offset).limit(limit))
        models = result.scalars().all()
        return [self._from_model(m) for m in models], total

    def _from_model(self, model: KnowledgeArticleModel) -> KnowledgeArticleEntity:
        return KnowledgeArticleEntity(
            id=model.id,
            source_id=model.source_id,
            external_id=model.external_id,
            title=model.title,
            content=model.content,
            content_type=model.content_type,
            url=model.url,
            author=model.author,
            summary=model.summary,
            language=model.language,
            tags=model.tags,
            extra_metadata=model.extra_metadata,
            checksum=model.checksum,
            published_at=model.published_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class SQLKnowledgeVersionRepository(
    SQLBaseRepository[KnowledgeVersionEntity, KnowledgeVersionModel], KnowledgeVersionRepository
):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = KnowledgeVersionModel

    async def list_by_article(self, article_id: str) -> list[KnowledgeVersionEntity]:
        result = await self.session.execute(
            select(KnowledgeVersionModel)
            .where(KnowledgeVersionModel.article_id == article_id)
            .order_by(KnowledgeVersionModel.version.desc())
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    async def get_latest(self, article_id: str) -> KnowledgeVersionEntity | None:
        result = await self.session.execute(
            select(KnowledgeVersionModel)
            .where(KnowledgeVersionModel.article_id == article_id)
            .order_by(KnowledgeVersionModel.version.desc())
            .limit(1)
        )
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    def _from_model(self, model: KnowledgeVersionModel) -> KnowledgeVersionEntity:
        return KnowledgeVersionEntity(
            id=model.id,
            article_id=model.article_id,
            version=model.version,
            content=model.content,
            checksum=model.checksum,
            change_summary=model.change_summary,
            created_at=model.created_at,
        )
