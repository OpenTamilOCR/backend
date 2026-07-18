# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime
from hashlib import sha256

from tamilocr_backend.application.knowledge.schemas import (
    KnowledgeArticleResponse,
    KnowledgeSearchRequest,
    KnowledgeSourceCreateRequest,
    KnowledgeSourceResponse,
    PaginatedKnowledgeArticleResponse,
)
from tamilocr_backend.config.constants import KnowledgeSourceType, SyncInterval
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
from tamilocr_backend.infrastructure.integrations import (
    ProviderRegistry,
)
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.shared.exceptions import ConflictError, NotFoundError
from tamilocr_backend.shared.utils import generate_id

logger = get_logger(__name__)


class KnowledgeService:
    def __init__(
        self,
        source_repo: KnowledgeSourceRepository,
        article_repo: KnowledgeArticleRepository,
        version_repo: KnowledgeVersionRepository,
    ) -> None:
        self._source_repo = source_repo
        self._article_repo = article_repo
        self._version_repo = version_repo

    async def create_source(
        self, request: KnowledgeSourceCreateRequest, owner_id: str | None = None
    ) -> KnowledgeSourceResponse:
        existing = await self._source_repo.get_by_url(request.url)
        if existing:
            raise ConflictError(message=f'Source with URL "{request.url}" already exists')

        now = datetime.now(UTC)
        source = KnowledgeSourceEntity(
            id=generate_id(),
            name=request.name,
            source_type=KnowledgeSourceType(request.source_type),
            url=request.url,
            provider=request.provider,
            sync_interval=SyncInterval(request.sync_interval),
            config=request.config,
            owner_id=owner_id,
            created_at=now,
            updated_at=now,
        )
        created = await self._source_repo.create(source)
        logger.info('Knowledge source created', source_id=created.id, provider=request.provider)
        return self._source_to_response(created)

    async def sync_source(self, source_id: str) -> KnowledgeSourceResponse:
        source = await self._source_repo.get(source_id)
        if not source:
            raise NotFoundError(message='Knowledge source not found')

        registry = ProviderRegistry.get_instance()
        provider = registry.get(source.provider)
        if not provider:
            raise ValueError(f'Provider "{source.provider}" is not registered')

        now = datetime.now(UTC)
        try:
            results = await provider.fetch(source.url)
            for result in results:
                existing = await self._article_repo.get_by_external_id(source_id, result.external_id)
                checksum = sha256(result.content.encode()).hexdigest()
                if existing:
                    if existing.checksum != checksum:
                        await self._version_repo.create(
                            KnowledgeVersionEntity(
                                article_id=existing.id,
                                version=1,
                                content=result.content,
                                checksum=checksum,
                                created_at=now,
                            )
                        )
                    existing.content = result.content
                    existing.checksum = checksum
                    existing.updated_at = now
                    await self._article_repo.update(existing)
                else:
                    article = KnowledgeArticleEntity(
                        id=generate_id(),
                        source_id=source_id,
                        external_id=result.external_id,
                        title=result.title,
                        content=result.content,
                        content_type=result.content_type,
                        url=result.url,
                        author=result.author,
                        summary=result.summary,
                        language=result.language,
                        tags=result.tags,
                        extra_metadata=result.metadata,
                        checksum=checksum,
                        published_at=result.published_at,
                        created_at=now,
                        updated_at=now,
                    )
                    await self._article_repo.create(article)

            source.last_sync_at = now
            source.last_sync_status = 'success'
            source.error_message = None
        except Exception as e:
            source.last_sync_at = now
            source.last_sync_status = 'failed'
            source.error_message = str(e)
            logger.error('Knowledge sync failed', source_id=source_id, error=str(e))

        source.updated_at = now
        updated = await self._source_repo.update(source)
        return self._source_to_response(updated)

    async def list_sources(self) -> list[KnowledgeSourceResponse]:
        sources = await self._source_repo.list()
        return [self._source_to_response(s) for s in sources[0]]

    async def get_source(self, source_id: str) -> KnowledgeSourceResponse:
        source = await self._source_repo.get(source_id)
        if not source:
            raise NotFoundError(message='Knowledge source not found')
        return self._source_to_response(source)

    async def delete_source(self, source_id: str) -> None:
        source = await self._source_repo.get(source_id)
        if not source:
            raise NotFoundError(message='Knowledge source not found')
        await self._source_repo.delete(source_id)

    async def search_articles(self, request: KnowledgeSearchRequest) -> PaginatedKnowledgeArticleResponse:
        articles, total = await self._article_repo.search(
            query=request.q,
            tags=request.tags,
            offset=request.offset,
            limit=request.limit,
        )
        return PaginatedKnowledgeArticleResponse(
            items=[self._article_to_response(a) for a in articles],
            total=total,
            offset=request.offset,
            limit=request.limit,
        )

    async def list_articles(
        self, source_id: str, offset: int = 0, limit: int = 20
    ) -> PaginatedKnowledgeArticleResponse:
        articles, total = await self._article_repo.list_by_source(source_id, offset=offset, limit=limit)
        return PaginatedKnowledgeArticleResponse(
            items=[self._article_to_response(a) for a in articles],
            total=total,
            offset=offset,
            limit=limit,
        )

    @staticmethod
    def _source_to_response(entity: KnowledgeSourceEntity) -> KnowledgeSourceResponse:
        return KnowledgeSourceResponse(
            id=entity.id,
            name=entity.name,
            source_type=entity.source_type.value if hasattr(entity.source_type, 'value') else entity.source_type,
            url=entity.url,
            provider=entity.provider,
            is_active=entity.is_active,
            sync_interval=entity.sync_interval.value
            if hasattr(entity.sync_interval, 'value')
            else entity.sync_interval,
            last_sync_at=entity.last_sync_at,
            last_sync_status=entity.last_sync_status,
            error_message=entity.error_message,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )

    @staticmethod
    def _article_to_response(entity: KnowledgeArticleEntity) -> KnowledgeArticleResponse:
        return KnowledgeArticleResponse(
            id=entity.id,
            source_id=entity.source_id,
            external_id=entity.external_id,
            title=entity.title,
            content_type=entity.content_type,
            url=entity.url,
            author=entity.author,
            summary=entity.summary,
            language=entity.language,
            tags=entity.tags,
            published_at=entity.published_at,
            created_at=entity.created_at,
        )
