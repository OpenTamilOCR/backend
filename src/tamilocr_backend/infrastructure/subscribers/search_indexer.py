# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime

from tamilocr_backend.domain.services.event_bus import DomainEvent, EventBus
from tamilocr_backend.domain.services.search import SearchBackend, SearchDocument
from tamilocr_backend.infrastructure.logging.setup import get_logger

logger = get_logger(__name__)

EVENT_CONTENT_CREATED = 'ContentDocumentCreated'
EVENT_CONTENT_UPDATED = 'ContentDocumentUpdated'
EVENT_CONTENT_DELETED = 'ContentDocumentDeleted'
EVENT_DATASET_CREATED = 'DatasetCreated'
EVENT_DATASET_UPDATED = 'DatasetUpdated'
EVENT_KNOWLEDGE_ARTICLE_CREATED = 'KnowledgeArticleCreated'
EVENT_KNOWLEDGE_ARTICLE_UPDATED = 'KnowledgeArticleUpdated'
EVENT_KNOWLEDGE_ARTICLE_DELETED = 'KnowledgeArticleDeleted'


def _to_search_document(event: DomainEvent) -> SearchDocument | None:
    payload = event.payload
    content_type = payload.get('content_type', '')
    if not content_type:
        return None
    return SearchDocument(
        id=event.aggregate_id or payload.get('id', ''),
        title=payload.get('title', ''),
        content=payload.get('content', payload.get('body', '')),
        content_type=content_type,
        url=payload.get('url', ''),
        description=payload.get('description', payload.get('excerpt', '')),
        tags=payload.get('tags', []),
        author=payload.get('author', payload.get('author_id', '')),
        published_at=payload.get('published_at') or payload.get('created_at') or datetime.now(),
        metadata=payload.get('metadata', {}),
    )


def register_search_subscribers(event_bus: EventBus, search_backend: SearchBackend) -> None:
    async def _index(event: DomainEvent) -> None:
        doc = _to_search_document(event)
        if doc is None:
            return
        try:
            await search_backend.index(doc)
        except Exception:
            logger.exception('Failed to index search document', event_type=event.event_type)

    async def _delete(event: DomainEvent) -> None:
        doc_id = event.aggregate_id or event.payload.get('id', '')
        if not doc_id:
            return
        try:
            await search_backend.delete(doc_id)
        except Exception:
            logger.exception('Failed to delete search document', event_type=event.event_type)

    index_events = [
        EVENT_CONTENT_CREATED,
        EVENT_CONTENT_UPDATED,
        EVENT_DATASET_CREATED,
        EVENT_DATASET_UPDATED,
        EVENT_KNOWLEDGE_ARTICLE_CREATED,
        EVENT_KNOWLEDGE_ARTICLE_UPDATED,
    ]
    delete_events = [
        EVENT_CONTENT_DELETED,
        EVENT_KNOWLEDGE_ARTICLE_DELETED,
    ]

    for event_type in index_events:
        event_bus.subscribe(event_type, _index)

    for event_type in delete_events:
        event_bus.subscribe(event_type, _delete)

    logger.info('Search subscribers registered', index_events=len(index_events), delete_events=len(delete_events))
