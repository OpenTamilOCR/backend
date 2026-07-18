# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime
from typing import Any

from tamilocr_backend.config.constants import ModelEngine, ModelStatus
from tamilocr_backend.domain.value_objects.base import BaseEntity
from tamilocr_backend.domain.value_objects.metrics import BenchmarkMetrics


class ModelEntity(BaseEntity):
    name: str
    slug: str
    description: str
    engine: ModelEngine
    engine_version: str
    status: ModelStatus = ModelStatus.EXPERIMENTAL
    current_version: str
    license: str = 'Apache-2.0'
    language: str = 'tam'
    metrics: BenchmarkMetrics | None = None
    extra_metadata: dict[str, Any] = {}
    tags: list[str] = []
    is_public: bool = True
    owner_id: str | None = None
    created_at: datetime
    updated_at: datetime


class ModelVersionEntity(BaseEntity):
    model_id: str
    version: str
    previous_version: str | None = None
    change_log: str = ''
    training_dataset_id: str | None = None
    training_dataset_version: str | None = None
    training_experiment_id: str | None = None
    training_config: dict[str, Any] = {}
    metrics: BenchmarkMetrics | None = None
    file_checksums: dict[str, str] = {}
    file_sizes: dict[str, int] = {}
    is_published: bool = False
    published_at: datetime | None = None
    created_at: datetime
