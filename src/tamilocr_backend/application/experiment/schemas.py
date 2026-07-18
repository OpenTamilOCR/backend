# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ExperimentCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=256)
    description: str = ''
    hypothesis: str = ''
    experiment_type: str = Field(..., pattern='^(ocr|benchmark|training|preprocessing|other)$')
    dataset_id: str | None = None
    dataset_version: str | None = None
    model_id: str | None = None
    configuration: dict[str, Any] = {}
    hyperparameters: dict[str, Any] = {}
    environment: dict[str, Any] = {}
    tags: list[str] = []


class ExperimentUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    hypothesis: str | None = None
    status: str | None = Field(None, pattern='^(proposed|running|completed|failed|cancelled)$')
    configuration: dict[str, Any] | None = None
    hyperparameters: dict[str, Any] | None = None
    results: dict[str, Any] | None = None
    metrics: dict[str, float] | None = None
    analysis: str | None = None
    conclusion: str | None = None
    tags: list[str] | None = None


class ExperimentResponse(BaseModel):
    id: str
    name: str
    description: str
    hypothesis: str
    status: str
    experiment_type: str
    dataset_id: str | None = None
    dataset_version: str | None = None
    model_id: str | None = None
    configuration: dict[str, Any]
    hyperparameters: dict[str, Any]
    environment: dict[str, Any]
    results: dict[str, Any]
    metrics: dict[str, float]
    analysis: str | None = None
    conclusion: str | None = None
    tags: list[str]
    owner_id: str | None = None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None


class PaginatedExperimentResponse(BaseModel):
    items: list[ExperimentResponse]
    total: int
    offset: int
    limit: int
