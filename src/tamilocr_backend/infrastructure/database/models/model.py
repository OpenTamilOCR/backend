# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from tamilocr_backend.infrastructure.database.base import Base, TimestampMixin


class ModelModel(Base, TimestampMixin):
    __tablename__ = 'models'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    slug: Mapped[str] = mapped_column(String(256), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default='')
    engine: Mapped[str] = mapped_column(String(64), nullable=False)
    engine_version: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default='experimental')
    current_version: Mapped[str] = mapped_column(String(32), nullable=False)
    license: Mapped[str] = mapped_column(String(64), default='Apache-2.0')
    language: Mapped[str] = mapped_column(String(16), default='tam')
    metrics: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    extra_metadata: Mapped[dict] = mapped_column('metadata', JSONB, default=dict)
    tags: Mapped[list] = mapped_column(JSONB, default=list)
    is_public: Mapped[bool] = mapped_column(Boolean, default=True)
    owner_id: Mapped[str | None] = mapped_column(String(64), ForeignKey('users.id'), nullable=True)


class ModelVersionModel(Base, TimestampMixin):
    __tablename__ = 'model_versions'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    model_id: Mapped[str] = mapped_column(String(64), ForeignKey('models.id'), nullable=False, index=True)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    previous_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    change_log: Mapped[str] = mapped_column(Text, default='')
    training_dataset_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    training_dataset_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    training_experiment_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    training_config: Mapped[dict] = mapped_column(JSONB, default=dict)
    metrics: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    file_checksums: Mapped[dict] = mapped_column(JSONB, default=dict)
    file_sizes: Mapped[dict] = mapped_column(JSONB, default=dict)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    published_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)
