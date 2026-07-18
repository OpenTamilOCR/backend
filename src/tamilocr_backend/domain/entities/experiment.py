# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime
from typing import Any

from tamilocr_backend.domain.value_objects.base import BaseEntity


class ExperimentEntity(BaseEntity):
    name: str
    description: str
    hypothesis: str
    status: str = 'proposed'
    experiment_type: str
    dataset_id: str | None = None
    dataset_version: str | None = None
    model_id: str | None = None
    configuration: dict[str, Any] = {}
    hyperparameters: dict[str, Any] = {}
    environment: dict[str, Any] = {}
    results: dict[str, Any] = {}
    metrics: dict[str, float] = {}
    analysis: str | None = None
    conclusion: str | None = None
    tags: list[str] = []
    owner_id: str | None = None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None
