# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime

from tamilocr_backend.config.constants import ContentStatus, ContentType
from tamilocr_backend.domain.value_objects.base import BaseEntity


class ContentDocumentEntity(BaseEntity):
    title: str
    slug: str
    content_type: ContentType
    status: ContentStatus = ContentStatus.DRAFT
    body: str = ''
    body_format: str = 'markdown'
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


class ContentVersionEntity(BaseEntity):
    document_id: str
    version: int = 1
    title: str
    body: str
    change_summary: str = ''
    author_id: str | None = None
    created_at: datetime


class ContentCategoryEntity(BaseEntity):
    name: str
    slug: str
    description: str = ''
    parent_id: str | None = None
    sort_order: int = 0
    created_at: datetime
    updated_at: datetime
