# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from tamilocr_backend.infrastructure.database.base import Base, TimestampMixin


class KnowledgeSourceModel(Base, TimestampMixin):
    __tablename__ = 'knowledge_sources'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    url: Mapped[str] = mapped_column(String(512), default='')
    provider: Mapped[str] = mapped_column(String(128), default='')
    is_active: Mapped[bool] = mapped_column(default=True)
    sync_interval: Mapped[str] = mapped_column(String(32), default='')
    last_sync_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_sync_status: Mapped[str] = mapped_column(String(32), default='')
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_id: Mapped[str | None] = mapped_column(String(64), ForeignKey('users.id'), nullable=True)
    config: Mapped[dict] = mapped_column(JSON, default=dict)


class KnowledgeArticleModel(Base, TimestampMixin):
    __tablename__ = 'knowledge_articles'

    __table_args__ = (Index('ix_knowledge_articles_source_external', 'source_id', 'external_id'),)

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(64), ForeignKey('knowledge_sources.id'), nullable=False)
    external_id: Mapped[str] = mapped_column(String(256), nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    content: Mapped[str] = mapped_column(Text, default='')
    content_type: Mapped[str] = mapped_column(String(64), default='')
    url: Mapped[str] = mapped_column(String(512), default='')
    author: Mapped[str | None] = mapped_column(String(256), nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    language: Mapped[str] = mapped_column(String(16), default='')
    tags: Mapped[list] = mapped_column(JSON, default=list)
    extra_metadata: Mapped[dict] = mapped_column(JSON, default=dict)
    checksum: Mapped[str | None] = mapped_column(String(128), nullable=True)
    published_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class KnowledgeVersionModel(Base, TimestampMixin):
    __tablename__ = 'knowledge_versions'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    article_id: Mapped[str] = mapped_column(String(64), ForeignKey('knowledge_articles.id'), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, default='')
    checksum: Mapped[str] = mapped_column(String(128), default='')
    change_summary: Mapped[str] = mapped_column(String(512), default='')
