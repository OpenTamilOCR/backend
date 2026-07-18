# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from tamilocr_backend.api.dependencies import (
    get_content_service,
    get_current_user,
)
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
from tamilocr_backend.application.content.service import ContentManagementService
from tamilocr_backend.domain.entities.user import UserEntity

router = APIRouter(prefix='/content', tags=['content'])


@router.post(
    '',
    response_model=ContentDocumentResponse,
    status_code=status.HTTP_201_CREATED,
    description='Create a new content document.',
)
async def create_document(
    request: ContentDocumentCreateRequest,
    _current_user: UserEntity = Depends(get_current_user),
    content_service: ContentManagementService = Depends(get_content_service),
) -> ContentDocumentResponse:
    return await content_service.create_document(request, author_id=_current_user.id)


@router.get(
    '',
    response_model=PaginatedContentResponse,
    description='List published content documents.',
)
async def list_documents(
    content_type: str | None = Query(None, description='Filter by content type'),
    category: str | None = Query(None, description='Filter by category'),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    content_service: ContentManagementService = Depends(get_content_service),
) -> PaginatedContentResponse:
    return await content_service.list_documents(
        content_type=content_type, category=category, offset=offset, limit=limit
    )


@router.get(
    '/search',
    response_model=PaginatedContentResponse,
    description='Search content documents.',
)
async def search_documents(
    q: str = Query(..., min_length=1, description='Search query'),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    content_service: ContentManagementService = Depends(get_content_service),
) -> PaginatedContentResponse:
    return await content_service.search_documents(query=q, offset=offset, limit=limit)


@router.get(
    '/slug/{slug}',
    response_model=ContentDocumentResponse,
    description='Get a content document by slug.',
)
async def get_document_by_slug(
    slug: str,
    content_service: ContentManagementService = Depends(get_content_service),
) -> ContentDocumentResponse:
    return await content_service.get_document_by_slug(slug)


@router.get(
    '/{doc_id}',
    response_model=ContentDocumentResponse,
    description='Get a content document by ID.',
)
async def get_document(
    doc_id: str,
    content_service: ContentManagementService = Depends(get_content_service),
) -> ContentDocumentResponse:
    return await content_service.get_document(doc_id)


@router.put(
    '/{doc_id}',
    response_model=ContentDocumentResponse,
    description='Update a content document.',
)
async def update_document(
    doc_id: str,
    request: ContentDocumentUpdateRequest,
    _current_user: UserEntity = Depends(get_current_user),
    content_service: ContentManagementService = Depends(get_content_service),
) -> ContentDocumentResponse:
    return await content_service.update_document(doc_id, request)


@router.delete(
    '/{doc_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    description='Delete a content document.',
)
async def delete_document(
    doc_id: str,
    _current_user: UserEntity = Depends(get_current_user),
    content_service: ContentManagementService = Depends(get_content_service),
) -> None:
    await content_service.delete_document(doc_id)


@router.post(
    '/{doc_id}/publish',
    response_model=ContentDocumentResponse,
    description='Publish a content document.',
)
async def publish_document(
    doc_id: str,
    request: ContentPublishRequest | None = None,
    _current_user: UserEntity = Depends(get_current_user),
    content_service: ContentManagementService = Depends(get_content_service),
) -> ContentDocumentResponse:
    return await content_service.publish_document(doc_id, request)


@router.post(
    '/{doc_id}/unpublish',
    response_model=ContentDocumentResponse,
    description='Unpublish a content document.',
)
async def unpublish_document(
    doc_id: str,
    _current_user: UserEntity = Depends(get_current_user),
    content_service: ContentManagementService = Depends(get_content_service),
) -> ContentDocumentResponse:
    return await content_service.unpublish_document(doc_id)


@router.post(
    '/{doc_id}/archive',
    response_model=ContentDocumentResponse,
    description='Archive a content document.',
)
async def archive_document(
    doc_id: str,
    _current_user: UserEntity = Depends(get_current_user),
    content_service: ContentManagementService = Depends(get_content_service),
) -> ContentDocumentResponse:
    return await content_service.archive_document(doc_id)


@router.get(
    '/{doc_id}/versions',
    response_model=list[ContentVersionResponse],
    description='List versions of a content document.',
)
async def list_versions(
    doc_id: str,
    content_service: ContentManagementService = Depends(get_content_service),
) -> list[ContentVersionResponse]:
    return await content_service.list_versions(doc_id)


@router.post(
    '/{doc_id}/versions',
    response_model=ContentVersionResponse,
    status_code=status.HTTP_201_CREATED,
    description='Create a new version of a content document.',
)
async def create_version(
    doc_id: str,
    _current_user: UserEntity = Depends(get_current_user),
    content_service: ContentManagementService = Depends(get_content_service),
) -> ContentVersionResponse:
    return await content_service.create_version(doc_id)


# Category endpoints


@router.post(
    '/categories',
    response_model=ContentCategoryResponse,
    status_code=status.HTTP_201_CREATED,
    description='Create a content category.',
)
async def create_category(
    request: ContentCategoryCreateRequest,
    _current_user: UserEntity = Depends(get_current_user),
    content_service: ContentManagementService = Depends(get_content_service),
) -> ContentCategoryResponse:
    return await content_service.create_category(request)


@router.get(
    '/categories',
    response_model=list[ContentCategoryResponse],
    description='List content categories.',
)
async def list_categories(
    content_service: ContentManagementService = Depends(get_content_service),
) -> list[ContentCategoryResponse]:
    return await content_service.list_categories()


@router.put(
    '/categories/{cat_id}',
    response_model=ContentCategoryResponse,
    description='Update a content category.',
)
async def update_category(
    cat_id: str,
    request: ContentCategoryUpdateRequest,
    _current_user: UserEntity = Depends(get_current_user),
    content_service: ContentManagementService = Depends(get_content_service),
) -> ContentCategoryResponse:
    return await content_service.update_category(cat_id, request)


@router.delete(
    '/categories/{cat_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    description='Delete a content category.',
)
async def delete_category(
    cat_id: str,
    _current_user: UserEntity = Depends(get_current_user),
    content_service: ContentManagementService = Depends(get_content_service),
) -> None:
    await content_service.delete_category(cat_id)
