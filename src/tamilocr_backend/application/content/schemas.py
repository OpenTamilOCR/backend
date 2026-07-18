# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from tamilocr_backend.config.constants import ContentType


class ContentDocumentCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=512)
    content_type: ContentType
    body: str = ''
    body_format: str = 'markdown'
    excerpt: str | None = None
    category: str | None = None
    tags: list[str] = []
    is_featured: bool = False
    allow_comments: bool = True
    meta_title: str | None = None
    meta_description: str | None = None
    cover_image_url: str | None = None


class ContentDocumentUpdateRequest(BaseModel):
    title: str | None = None
    body: str | None = None
    body_format: str | None = None
    excerpt: str | None = None
    category: str | None = None
    tags: list[str] | None = None
    is_featured: bool | None = None
    allow_comments: bool | None = None
    meta_title: str | None = None
    meta_description: str | None = None
    cover_image_url: str | None = None


class ContentDocumentResponse(BaseModel):
    id: str
    title: str
    slug: str
    content_type: str
    status: str
    body: str
    body_format: str
    excerpt: str | None = None
    author_id: str | None = None
    category: str | None = None
    tags: list[str] = []
    is_featured: bool = False
    allow_comments: bool = True
    meta_title: str | None = None
    meta_description: str | None = None
    cover_image_url: str | None = None
    published_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class ContentVersionResponse(BaseModel):
    id: str
    document_id: str
    version: int
    title: str
    body: str
    change_summary: str
    author_id: str | None = None
    created_at: datetime


class ContentCategoryCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=256)
    description: str = ''
    parent_id: str | None = None
    sort_order: int = 0


class ContentCategoryUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    parent_id: str | None = None
    sort_order: int | None = None


class ContentCategoryResponse(BaseModel):
    id: str
    name: str
    slug: str
    description: str
    parent_id: str | None = None
    sort_order: int = 0
    created_at: datetime
    updated_at: datetime


class ContentPublishRequest(BaseModel):
    publish_at: datetime | None = None


class PaginatedContentResponse(BaseModel):
    items: list[ContentDocumentResponse]
    total: int
    offset: int = 0
    limit: int = 20
