# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from tamilocr_backend.api.dependencies import (
    get_current_user,
    get_knowledge_service,
)
from tamilocr_backend.application.knowledge.schemas import (
    KnowledgeSourceCreateRequest,
    KnowledgeSourceResponse,
    PaginatedKnowledgeArticleResponse,
)
from tamilocr_backend.application.knowledge.service import KnowledgeService
from tamilocr_backend.domain.entities.user import UserEntity

router = APIRouter(prefix='/knowledge', tags=['knowledge'])


@router.post(
    '/sources',
    response_model=KnowledgeSourceResponse,
    status_code=status.HTTP_201_CREATED,
    description='Register a new knowledge source for periodic synchronization.',
)
async def create_knowledge_source(
    request: KnowledgeSourceCreateRequest,
    _current_user: UserEntity = Depends(get_current_user),
    knowledge_service: KnowledgeService = Depends(get_knowledge_service),
) -> KnowledgeSourceResponse:
    return await knowledge_service.create_source(request, owner_id=_current_user.id)


@router.get(
    '/sources',
    response_model=list[KnowledgeSourceResponse],
    description='List all configured knowledge sources.',
)
async def list_knowledge_sources(
    knowledge_service: KnowledgeService = Depends(get_knowledge_service),
) -> list[KnowledgeSourceResponse]:
    return await knowledge_service.list_sources()


@router.get(
    '/sources/{source_id}',
    response_model=KnowledgeSourceResponse,
    description='Get knowledge source details.',
)
async def get_knowledge_source(
    source_id: str,
    knowledge_service: KnowledgeService = Depends(get_knowledge_service),
) -> KnowledgeSourceResponse:
    return await knowledge_service.get_source(source_id)


@router.post(
    '/sources/{source_id}/sync',
    response_model=KnowledgeSourceResponse,
    description='Trigger an immediate synchronization of a knowledge source.',
)
async def sync_knowledge_source(
    source_id: str,
    _current_user: UserEntity = Depends(get_current_user),
    knowledge_service: KnowledgeService = Depends(get_knowledge_service),
) -> KnowledgeSourceResponse:
    return await knowledge_service.sync_source(source_id)


@router.delete(
    '/sources/{source_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    description='Delete a knowledge source and its articles.',
)
async def delete_knowledge_source(
    source_id: str,
    _current_user: UserEntity = Depends(get_current_user),
    knowledge_service: KnowledgeService = Depends(get_knowledge_service),
) -> None:
    await knowledge_service.delete_source(source_id)


@router.get(
    '/articles',
    response_model=PaginatedKnowledgeArticleResponse,
    description='Search knowledge articles across all sources.',
)
async def search_knowledge_articles(
    q: str = Query(..., min_length=1),
    tags: str | None = Query(None, description='Comma-separated tag filter'),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    knowledge_service: KnowledgeService = Depends(get_knowledge_service),
) -> PaginatedKnowledgeArticleResponse:
    from tamilocr_backend.application.knowledge.schemas import KnowledgeSearchRequest

    tag_list = tags.split(',') if tags else None
    return await knowledge_service.search_articles(
        KnowledgeSearchRequest(q=q, tags=tag_list, offset=offset, limit=limit)
    )


@router.get(
    '/sources/{source_id}/articles',
    response_model=PaginatedKnowledgeArticleResponse,
    description='List articles from a specific knowledge source.',
)
async def list_source_articles(
    source_id: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    knowledge_service: KnowledgeService = Depends(get_knowledge_service),
) -> PaginatedKnowledgeArticleResponse:
    return await knowledge_service.list_articles(source_id, offset=offset, limit=limit)
