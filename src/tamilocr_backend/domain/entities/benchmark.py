# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime
from typing import Any

from tamilocr_backend.domain.value_objects.base import BaseEntity
from tamilocr_backend.domain.value_objects.metrics import BenchmarkMetrics


class BenchmarkRunEntity(BaseEntity):
    model_id: str
    model_version: str
    dataset_id: str
    dataset_version: str
    engine: str
    engine_version: str
    configuration: dict[str, Any] = {}
    environment: dict[str, Any] = {}
    reproducibility_seed: int | None = None
    started_at: datetime
    completed_at: datetime | None = None
    duration_seconds: float | None = None
    status: str = 'running'
    error_message: str | None = None
    created_at: datetime


class BenchmarkResultEntity(BaseEntity):
    run_id: str
    model_id: str
    model_version: str
    dataset_id: str
    dataset_version: str
    engine: str
    engine_version: str
    overall: BenchmarkMetrics
    by_document_type: dict[str, BenchmarkMetrics] = {}
    by_quality: dict[str, BenchmarkMetrics] = {}
    by_font: dict[str, BenchmarkMetrics] = {}
    detailed_results: dict[str, Any] = {}
    environment: dict[str, Any] = {}
    duration_seconds: float | None = None
    created_at: datetime
