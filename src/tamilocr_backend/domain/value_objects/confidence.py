# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class ConfidenceLevel(StrEnum):
    VERY_HIGH = 'very_high'
    HIGH = 'high'
    MEDIUM = 'medium'
    LOW = 'low'
    VERY_LOW = 'very_low'

    @classmethod
    def from_score(cls, score: float) -> ConfidenceLevel:
        if score >= 0.95:
            return cls.VERY_HIGH
        if score >= 0.85:
            return cls.HIGH
        if score >= 0.70:
            return cls.MEDIUM
        if score >= 0.50:
            return cls.LOW
        return cls.VERY_LOW


class ConfidenceScore(BaseModel):
    overall: float
    per_character: list[float] | None = None
    per_word: list[float] | None = None
    per_line: list[float] | None = None


class ConfidenceAnalysis(BaseModel):
    score: ConfidenceScore
    level: ConfidenceLevel
    low_confidence_regions: list[dict[str, Any]] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
