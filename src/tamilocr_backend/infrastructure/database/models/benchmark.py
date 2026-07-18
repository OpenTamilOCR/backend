# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from tamilocr_backend.infrastructure.database.base import Base, TimestampMixin


class BenchmarkRunModel(Base, TimestampMixin):
    __tablename__ = 'benchmark_runs'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    model_id: Mapped[str] = mapped_column(String(64), ForeignKey('models.id'), nullable=False, index=True)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    dataset_id: Mapped[str] = mapped_column(String(64), ForeignKey('datasets.id'), nullable=False, index=True)
    dataset_version: Mapped[str] = mapped_column(String(32), nullable=False)
    engine: Mapped[str] = mapped_column(String(64), nullable=False)
    engine_version: Mapped[str] = mapped_column(String(32), nullable=False)
    configuration: Mapped[dict] = mapped_column(JSONB, default=dict)
    environment: Mapped[dict] = mapped_column(JSONB, default=dict)
    reproducibility_seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    started_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[DateTime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default='running')
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)


class BenchmarkResultModel(Base, TimestampMixin):
    __tablename__ = 'benchmark_results'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    run_id: Mapped[str] = mapped_column(String(64), ForeignKey('benchmark_runs.id'), nullable=False, index=True)
    model_id: Mapped[str] = mapped_column(String(64), ForeignKey('models.id'), nullable=False, index=True)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    dataset_id: Mapped[str] = mapped_column(String(64), ForeignKey('datasets.id'), nullable=False, index=True)
    dataset_version: Mapped[str] = mapped_column(String(32), nullable=False)
    engine: Mapped[str] = mapped_column(String(64), nullable=False)
    engine_version: Mapped[str] = mapped_column(String(32), nullable=False)
    overall: Mapped[dict] = mapped_column(JSONB, nullable=False)
    by_document_type: Mapped[dict] = mapped_column(JSONB, default=dict)
    by_quality: Mapped[dict] = mapped_column(JSONB, default=dict)
    by_font: Mapped[dict] = mapped_column(JSONB, default=dict)
    detailed_results: Mapped[dict] = mapped_column(JSONB, default=dict)
    environment: Mapped[dict] = mapped_column(JSONB, default=dict)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
