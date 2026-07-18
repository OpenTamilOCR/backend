# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from tamilocr_backend.infrastructure.database.base import Base, TimestampMixin


class ContentDocumentModel(Base, TimestampMixin):
    __tablename__ = 'content_documents'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    slug: Mapped[str] = mapped_column(String(512), unique=True, nullable=False, index=True)
    content_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default='draft')
    body: Mapped[str] = mapped_column(Text, default='')
    body_format: Mapped[str] = mapped_column(String(32), default='')
    excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    author_id: Mapped[str | None] = mapped_column(String(64), ForeignKey('users.id'), nullable=True)
    category: Mapped[str | None] = mapped_column(String(128), nullable=True)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    allow_comments: Mapped[bool] = mapped_column(Boolean, default=True)
    meta_title: Mapped[str | None] = mapped_column(String(256), nullable=True)
    meta_description: Mapped[str | None] = mapped_column(String(512), nullable=True)
    cover_image_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    published_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ContentVersionModel(Base, TimestampMixin):
    __tablename__ = 'content_versions'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    document_id: Mapped[str] = mapped_column(String(64), ForeignKey('content_documents.id'), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    body: Mapped[str] = mapped_column(Text, default='')
    change_summary: Mapped[str] = mapped_column(String(512), default='')
    author_id: Mapped[str | None] = mapped_column(String(64), nullable=True)


class ContentCategoryModel(Base, TimestampMixin):
    __tablename__ = 'content_categories'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    slug: Mapped[str] = mapped_column(String(256), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(512), default='')
    parent_id: Mapped[str | None] = mapped_column(String(64), ForeignKey('content_categories.id'), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
