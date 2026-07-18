# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import re
from datetime import UTC, datetime

from tamilocr_backend.application.content.schemas import (
    ContentCategoryCreateRequest,
    ContentCategoryResponse,
    ContentCategoryUpdateRequest,
    ContentDocumentCreateRequest,
    ContentDocumentResponse,
    ContentDocumentUpdateRequest,
    ContentPublishRequest,
    ContentVersionResponse,
    PaginatedContentResponse,
)
from tamilocr_backend.config.constants import ContentStatus, ContentType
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
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.shared.exceptions import ConflictError, NotFoundError
from tamilocr_backend.shared.utils import generate_id

logger = get_logger(__name__)


def _slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_]+', '-', text)
    text = re.sub(r'-+', '-', text)
    return text.strip('-')


class ContentManagementService:
    def __init__(
        self,
        document_repo: ContentDocumentRepository,
        version_repo: ContentVersionRepository,
        category_repo: ContentCategoryRepository,
    ) -> None:
        self._doc_repo = document_repo
        self._version_repo = version_repo
        self._cat_repo = category_repo

    async def create_document(
        self, request: ContentDocumentCreateRequest, author_id: str | None = None
    ) -> ContentDocumentResponse:
        now = datetime.now(UTC)
        slug = _slugify(request.title)
        existing = await self._doc_repo.get_by_slug(slug)
        if existing:
            slug = f'{slug}-{generate_id()[:8]}'

        doc = ContentDocumentEntity(
            id=generate_id(),
            title=request.title,
            slug=slug,
            content_type=ContentType(request.content_type),
            body=request.body,
            body_format=request.body_format,
            excerpt=request.excerpt,
            author_id=author_id,
            category=request.category,
            tags=request.tags,
            is_featured=request.is_featured,
            allow_comments=request.allow_comments,
            meta_title=request.meta_title,
            meta_description=request.meta_description,
            cover_image_url=request.cover_image_url,
            created_at=now,
            updated_at=now,
        )
        created = await self._doc_repo.create(doc)
        logger.info('Content document created', doc_id=created.id, slug=slug)
        return self._doc_to_response(created)

    async def update_document(self, doc_id: str, request: ContentDocumentUpdateRequest) -> ContentDocumentResponse:
        doc = await self._doc_repo.get(doc_id)
        if not doc:
            raise NotFoundError(message='Content document not found')

        update_data = request.model_dump(exclude_unset=True)
        if 'tags' in update_data and update_data['tags'] is None:
            update_data['tags'] = []

        for field_name, value in update_data.items():
            if hasattr(doc, field_name):
                setattr(doc, field_name, value)

        doc.updated_at = datetime.now(UTC)
        updated = await self._doc_repo.update(doc)
        return self._doc_to_response(updated)

    async def publish_document(
        self, doc_id: str, request: ContentPublishRequest | None = None
    ) -> ContentDocumentResponse:
        doc = await self._doc_repo.get(doc_id)
        if not doc:
            raise NotFoundError(message='Content document not found')

        now = request.publish_at if request and request.publish_at else datetime.now(UTC)
        doc.status = ContentStatus.PUBLISHED
        doc.published_at = now
        doc.updated_at = datetime.now(UTC)
        updated = await self._doc_repo.update(doc)
        logger.info('Content document published', doc_id=doc_id)
        return self._doc_to_response(updated)

    async def unpublish_document(self, doc_id: str) -> ContentDocumentResponse:
        doc = await self._doc_repo.get(doc_id)
        if not doc:
            raise NotFoundError(message='Content document not found')

        doc.status = ContentStatus.DRAFT
        doc.updated_at = datetime.now(UTC)
        updated = await self._doc_repo.update(doc)
        logger.info('Content document unpublished', doc_id=doc_id)
        return self._doc_to_response(updated)

    async def archive_document(self, doc_id: str) -> ContentDocumentResponse:
        doc = await self._doc_repo.get(doc_id)
        if not doc:
            raise NotFoundError(message='Content document not found')

        doc.status = ContentStatus.ARCHIVED
        doc.updated_at = datetime.now(UTC)
        updated = await self._doc_repo.update(doc)
        logger.info('Content document archived', doc_id=doc_id)
        return self._doc_to_response(updated)

    async def get_document(self, doc_id: str) -> ContentDocumentResponse:
        doc = await self._doc_repo.get(doc_id)
        if not doc:
            raise NotFoundError(message='Content document not found')
        return self._doc_to_response(doc)

    async def get_document_by_slug(self, slug: str) -> ContentDocumentResponse:
        doc = await self._doc_repo.get_by_slug(slug)
        if not doc:
            raise NotFoundError(message='Content document not found')
        return self._doc_to_response(doc)

    async def list_documents(
        self,
        content_type: str | None = None,
        category: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> PaginatedContentResponse:
        docs, total = await self._doc_repo.list_published(
            content_type=content_type, category=category, offset=offset, limit=limit
        )
        return PaginatedContentResponse(
            items=[self._doc_to_response(d) for d in docs],
            total=total,
            offset=offset,
            limit=limit,
        )

    async def search_documents(self, query: str, offset: int = 0, limit: int = 20) -> PaginatedContentResponse:
        docs, total = await self._doc_repo.search(query=query, offset=offset, limit=limit)
        return PaginatedContentResponse(
            items=[self._doc_to_response(d) for d in docs],
            total=total,
            offset=offset,
            limit=limit,
        )

    async def delete_document(self, doc_id: str) -> None:
        doc = await self._doc_repo.get(doc_id)
        if not doc:
            raise NotFoundError(message='Content document not found')
        await self._doc_repo.delete(doc_id)
        logger.info('Content document deleted', doc_id=doc_id)

    async def create_version(self, doc_id: str, change_summary: str = '') -> ContentVersionResponse:
        doc = await self._doc_repo.get(doc_id)
        if not doc:
            raise NotFoundError(message='Content document not found')

        latest = await self._version_repo.get_latest(doc_id)
        version = (latest.version + 1) if latest else 1

        ver = ContentVersionEntity(
            id=generate_id(),
            document_id=doc_id,
            version=version,
            title=doc.title,
            body=doc.body,
            change_summary=change_summary,
            author_id=doc.author_id,
            created_at=datetime.now(UTC),
        )
        created = await self._version_repo.create(ver)
        logger.info('Content version created', doc_id=doc_id, version=version)
        return ContentVersionResponse(
            id=created.id,
            document_id=created.document_id,
            version=created.version,
            title=created.title,
            body=created.body,
            change_summary=created.change_summary,
            author_id=created.author_id,
            created_at=created.created_at,
        )

    async def list_versions(self, doc_id: str) -> list[ContentVersionResponse]:
        versions = await self._version_repo.list_by_document(doc_id)
        return [
            ContentVersionResponse(
                id=v.id,
                document_id=v.document_id,
                version=v.version,
                title=v.title,
                body=v.body,
                change_summary=v.change_summary,
                author_id=v.author_id,
                created_at=v.created_at,
            )
            for v in versions
        ]

    async def create_category(self, request: ContentCategoryCreateRequest) -> ContentCategoryResponse:
        slug = _slugify(request.name)
        existing = await self._cat_repo.get_by_slug(slug)
        if existing:
            raise ConflictError(message=f'Category with slug "{slug}" already exists')

        now = datetime.now(UTC)
        cat = ContentCategoryEntity(
            id=generate_id(),
            name=request.name,
            slug=slug,
            description=request.description,
            parent_id=request.parent_id,
            sort_order=request.sort_order,
            created_at=now,
            updated_at=now,
        )
        created = await self._cat_repo.create(cat)
        return self._cat_to_response(created)

    async def update_category(self, cat_id: str, request: ContentCategoryUpdateRequest) -> ContentCategoryResponse:
        cat = await self._cat_repo.get(cat_id)
        if not cat:
            raise NotFoundError(message='Content category not found')

        update_data = request.model_dump(exclude_unset=True)
        if 'name' in update_data and update_data['name']:
            update_data['slug'] = _slugify(update_data['name'])

        for field_name, value in update_data.items():
            if hasattr(cat, field_name):
                setattr(cat, field_name, value)

        cat.updated_at = datetime.now(UTC)
        updated = await self._cat_repo.update(cat)
        return self._cat_to_response(updated)

    async def list_categories(self) -> list[ContentCategoryResponse]:
        cats = await self._cat_repo.list()
        if isinstance(cats, tuple):
            cats = cats[0]
        return [self._cat_to_response(c) for c in cats]

    async def delete_category(self, cat_id: str) -> None:
        cat = await self._cat_repo.get(cat_id)
        if not cat:
            raise NotFoundError(message='Content category not found')
        await self._cat_repo.delete(cat_id)

    @staticmethod
    def _doc_to_response(entity: ContentDocumentEntity) -> ContentDocumentResponse:
        return ContentDocumentResponse(
            id=entity.id,
            title=entity.title,
            slug=entity.slug,
            content_type=entity.content_type.value if hasattr(entity.content_type, 'value') else entity.content_type,
            status=entity.status.value if hasattr(entity.status, 'value') else entity.status,
            body=entity.body,
            body_format=entity.body_format,
            excerpt=entity.excerpt,
            author_id=entity.author_id,
            category=entity.category,
            tags=entity.tags,
            is_featured=entity.is_featured,
            allow_comments=entity.allow_comments,
            meta_title=entity.meta_title,
            meta_description=entity.meta_description,
            cover_image_url=entity.cover_image_url,
            published_at=entity.published_at,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )

    @staticmethod
    def _cat_to_response(entity: ContentCategoryEntity) -> ContentCategoryResponse:
        return ContentCategoryResponse(
            id=entity.id,
            name=entity.name,
            slug=entity.slug,
            description=entity.description,
            parent_id=entity.parent_id,
            sort_order=entity.sort_order,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
