# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class DatasetCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=256)
    description: str = Field(..., max_length=5000)
    category: str = Field(..., max_length=128)
    license: str = 'CC-BY-4.0'
    language: str = 'tam'
    is_public: bool = True
    tags: list[str] = []


class DatasetUpdateRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=256)
    description: str | None = Field(None, max_length=5000)
    category: str | None = Field(None, max_length=128)
    is_public: bool | None = None
    tags: list[str] | None = None


class DatasetResponse(BaseModel):
    id: str
    name: str
    slug: str
    description: str
    version: str
    status: str
    category: str
    license: str
    language: str
    total_samples: int
    total_images: int
    is_public: bool
    tags: list[str]
    owner_id: str | None = None
    created_at: datetime
    updated_at: datetime


class DatasetVersionResponse(BaseModel):
    id: str
    dataset_id: str
    version: str
    change_log: str
    total_samples: int
    is_published: bool
    published_at: datetime | None = None
    created_at: datetime


class PaginatedDatasetResponse(BaseModel):
    items: list[DatasetResponse]
    total: int
    offset: int
    limit: int


class DatasetVersionCreateRequest(BaseModel):
    version: str = Field(..., min_length=1, max_length=32)
    change_log: str = ''
    previous_version: str | None = None


class AnnotationImportResponse(BaseModel):
    annotation_id: str
    sample_id: str
    image_path: str
    text: str
    dataset_id: str
