# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime

from tamilocr_backend.config.constants import KnowledgeSourceType, SyncInterval
from tamilocr_backend.domain.value_objects.base import BaseEntity


class KnowledgeSourceEntity(BaseEntity):
    name: str
    source_type: KnowledgeSourceType
    url: str
    provider: str
    is_active: bool = True
    sync_interval: SyncInterval = SyncInterval.DAILY
    last_sync_at: datetime | None = None
    last_sync_status: str = 'never'
    error_message: str | None = None
    owner_id: str | None = None
    config: dict = {}
    created_at: datetime
    updated_at: datetime


class KnowledgeArticleEntity(BaseEntity):
    source_id: str
    external_id: str
    title: str
    content: str
    content_type: str = 'text'
    url: str
    author: str | None = None
    summary: str | None = None
    language: str = 'en'
    tags: list[str] = []
    extra_metadata: dict = {}
    checksum: str | None = None
    published_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class KnowledgeVersionEntity(BaseEntity):
    article_id: str
    version: int = 1
    content: str
    checksum: str
    change_summary: str = ''
    created_at: datetime
