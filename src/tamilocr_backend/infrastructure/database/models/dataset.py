# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from tamilocr_backend.infrastructure.database.base import Base, TimestampMixin


class DatasetModel(Base, TimestampMixin):
    __tablename__ = 'datasets'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    slug: Mapped[str] = mapped_column(String(256), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default='')
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default='draft')
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    license: Mapped[str] = mapped_column(String(64), default='CC-BY-4.0')
    language: Mapped[str] = mapped_column(String(16), default='tam')
    script: Mapped[str] = mapped_column(String(32), default='Tamil')
    document_types: Mapped[list] = mapped_column(JSONB, default=list)
    annotation_level: Mapped[str] = mapped_column(String(32), default='line')
    annotation_format: Mapped[str] = mapped_column(String(32), default='canonical_json')
    total_samples: Mapped[int] = mapped_column(Integer, default=0)
    total_images: Mapped[int] = mapped_column(Integer, default=0)
    statistics: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    extra_metadata: Mapped[dict] = mapped_column('metadata', JSONB, default=dict)
    tags: Mapped[list] = mapped_column(JSONB, default=list)
    is_public: Mapped[bool] = mapped_column(Boolean, default=True)
    owner_id: Mapped[str | None] = mapped_column(String(64), ForeignKey('users.id'), nullable=True)
    parent_version: Mapped[str | None] = mapped_column(String(32), nullable=True)


class DatasetVersionModel(Base, TimestampMixin):
    __tablename__ = 'dataset_versions'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    dataset_id: Mapped[str] = mapped_column(String(64), ForeignKey('datasets.id'), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    previous_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    change_log: Mapped[str] = mapped_column(Text, default='')
    total_samples: Mapped[int] = mapped_column(Integer, default=0)
    checksums: Mapped[dict] = mapped_column(JSONB, default=dict)
    manifest: Mapped[dict] = mapped_column(JSONB, default=dict)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    published_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AnnotationModel(Base, TimestampMixin):
    __tablename__ = 'annotations'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    sample_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    dataset_id: Mapped[str] = mapped_column(String(64), ForeignKey('datasets.id'), nullable=False, index=True)
    dataset_version: Mapped[str] = mapped_column(String(32), nullable=False)
    image_path: Mapped[str] = mapped_column(String(512), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(16), default='tam')
    script: Mapped[str] = mapped_column(String(32), default='Tamil')
    level: Mapped[str] = mapped_column(String(32), default='line')
    bounding_box: Mapped[dict] = mapped_column(JSONB, nullable=False)
    ground_truth_tier: Mapped[str] = mapped_column(String(16), default='silver')
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    extra_metadata: Mapped[dict] = mapped_column('metadata', JSONB, default=dict)
