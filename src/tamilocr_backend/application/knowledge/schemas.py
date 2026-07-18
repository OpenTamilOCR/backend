# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class KnowledgeSourceCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=256)
    source_type: str = Field(..., description='github, hugging_face, arxiv, rss_feed, website, public_api')
    url: str = Field(..., description='Source URL to fetch from')
    provider: str = Field(..., description='Provider name (e.g. github, arxiv, rss)')
    sync_interval: str = 'daily'
    config: dict = {}


class KnowledgeSourceResponse(BaseModel):
    id: str
    name: str
    source_type: str
    url: str
    provider: str
    is_active: bool
    sync_interval: str
    last_sync_at: datetime | None = None
    last_sync_status: str
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class KnowledgeArticleResponse(BaseModel):
    id: str
    source_id: str
    external_id: str
    title: str
    content_type: str
    url: str
    author: str | None = None
    summary: str | None = None
    language: str
    tags: list[str]
    published_at: datetime | None = None
    created_at: datetime


class PaginatedKnowledgeArticleResponse(BaseModel):
    items: list[KnowledgeArticleResponse]
    total: int
    offset: int
    limit: int


class KnowledgeSearchRequest(BaseModel):
    q: str = Field(..., min_length=1)
    tags: list[str] | None = None
    offset: int = 0
    limit: int = 20
