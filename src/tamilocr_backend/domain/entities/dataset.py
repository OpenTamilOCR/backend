# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime
from typing import Any

from tamilocr_backend.config.constants import (
    AnnotationFormat,
    AnnotationLevel,
    DatasetStatus,
    DocumentType,
    GroundTruthTier,
)
from tamilocr_backend.domain.value_objects.base import BaseEntity
from tamilocr_backend.domain.value_objects.metrics import DatasetStatistics


class DatasetEntity(BaseEntity):
    name: str
    slug: str
    description: str
    version: str
    status: DatasetStatus = DatasetStatus.DRAFT
    category: str
    license: str = 'CC-BY-4.0'
    language: str = 'tam'
    script: str = 'Tamil'
    document_types: list[DocumentType]
    annotation_level: AnnotationLevel = AnnotationLevel.LINE
    annotation_format: AnnotationFormat = AnnotationFormat.CANONICAL_JSON
    total_samples: int = 0
    total_images: int = 0
    statistics: DatasetStatistics | None = None
    extra_metadata: dict[str, Any] = {}
    tags: list[str] = []
    is_public: bool = True
    owner_id: str | None = None
    parent_version: str | None = None
    created_at: datetime
    updated_at: datetime


class DatasetVersionEntity(BaseEntity):
    dataset_id: str
    version: str
    previous_version: str | None = None
    change_log: str = ''
    total_samples: int = 0
    checksums: dict[str, str] = {}
    manifest: dict[str, Any] = {}
    is_published: bool = False
    published_at: datetime | None = None
    created_at: datetime


class AnnotationEntity(BaseEntity):
    sample_id: str
    dataset_id: str
    dataset_version: str
    image_path: str
    text: str
    language: str = 'tam'
    script: str = 'Tamil'
    level: AnnotationLevel = AnnotationLevel.LINE
    bounding_box: dict[str, Any]
    ground_truth_tier: GroundTruthTier = GroundTruthTier.SILVER
    verified: bool = False
    extra_metadata: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime
