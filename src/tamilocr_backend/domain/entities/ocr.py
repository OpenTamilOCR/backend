# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime
from typing import Any

from tamilocr_backend.domain.value_objects.base import BaseEntity
from tamilocr_backend.domain.value_objects.confidence import ConfidenceLevel


class OCRRequestEntity(BaseEntity):
    image_path: str
    image_format: str
    image_size_bytes: int
    engine: str = 'tesseract'
    model_version: str | None = None
    language: str = 'tam'
    options: dict[str, Any] = {}
    preprocess: bool = True
    postprocess: bool = True
    spell_correct: bool = True
    output_format: str = 'json'
    created_at: datetime


class OCRResultEntity(BaseEntity):
    request_id: str
    text: str
    confidence: float
    confidence_level: ConfidenceLevel
    engine: str
    engine_version: str
    processing_time_ms: float
    stages: dict[str, Any] = {}
    lines: list[dict[str, Any]] = []
    words: list[dict[str, Any]] = []
    characters: list[dict[str, Any]] = []
    warnings: list[str] = []
    errors: list[str] = []
    extra_metadata: dict[str, Any] = {}
    created_at: datetime
