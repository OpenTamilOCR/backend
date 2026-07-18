# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class BenchmarkRunCreateRequest(BaseModel):
    model_id: str = Field(..., description='ID of the model to benchmark')
    model_version: str = Field(..., description='Version of the model')
    dataset_id: str = Field(..., description='ID of the dataset to benchmark against')
    dataset_version: str = Field(..., description='Version of the dataset')
    engine: str = Field(..., max_length=64, description='OCR engine identifier')
    engine_version: str = Field(..., max_length=64, description='Engine version')


class BenchmarkRunResponse(BaseModel):
    id: str
    model_id: str
    model_version: str
    dataset_id: str
    dataset_version: str
    engine: str
    engine_version: str
    status: str
    duration_seconds: float | None = None
    error_message: str | None = None
    started_at: datetime
    completed_at: datetime | None = None
    created_at: datetime


class BenchmarkResultResponse(BaseModel):
    id: str
    run_id: str
    model_id: str
    model_version: str
    dataset_id: str
    dataset_version: str
    engine: str
    engine_version: str
    overall: dict[str, Any]
    duration_seconds: float | None = None
    created_at: datetime


class PaginatedBenchmarkResultResponse(BaseModel):
    items: list[BenchmarkResultResponse]
    total: int
    offset: int
    limit: int


class LeaderboardEntryResponse(BaseModel):
    model_id: str
    model_version: str
    engine: str
    overall_cer: float | None = None
    overall_wer: float | None = None
    overall_accuracy: float | None = None
    dataset_id: str
    dataset_version: str
    created_at: datetime
