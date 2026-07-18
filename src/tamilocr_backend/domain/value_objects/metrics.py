# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from pydantic import BaseModel, Field


class BenchmarkMetrics(BaseModel):
    cer: float | None = None
    wer: float | None = None
    accuracy: float | None = None
    precision: float | None = None
    recall: float | None = None
    f1_score: float | None = None
    latency_ms: float | None = None
    throughput_pages_per_sec: float | None = None
    memory_mb: float | None = None
    gpu_memory_mb: float | None = None


class DatasetStatistics(BaseModel):
    total_samples: int = 0
    total_images: int = 0
    total_annotations: int = 0
    character_count: int = 0
    unique_characters: int = 0
    tamil_character_coverage: float = 0.0
    split_distribution: dict[str, int] = Field(default_factory=dict)
    document_type_distribution: dict[str, int] = Field(default_factory=dict)
    font_distribution: dict[str, int] = Field(default_factory=dict)
    quality_distribution: dict[str, int] = Field(default_factory=dict)
    image_dimensions: dict[str, float] | None = None
    annotation_accuracy: float | None = None
    inter_annotator_agreement: float | None = None
    duplicate_count: int = 0
