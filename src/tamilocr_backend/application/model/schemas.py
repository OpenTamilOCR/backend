# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ModelCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=256)
    description: str = Field(..., max_length=5000)
    engine: str = Field(..., max_length=64)
    engine_version: str = Field(..., max_length=64)
    license: str = 'Apache-2.0'
    language: str = 'tam'
    is_public: bool = True
    tags: list[str] = []


class ModelUpdateRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=256)
    description: str | None = Field(None, max_length=5000)
    is_public: bool | None = None
    tags: list[str] | None = None


class ModelResponse(BaseModel):
    id: str
    name: str
    slug: str
    description: str
    engine: str
    engine_version: str
    status: str
    current_version: str
    license: str
    language: str
    is_public: bool
    tags: list[str]
    owner_id: str | None = None
    created_at: datetime
    updated_at: datetime


class ModelVersionResponse(BaseModel):
    id: str
    model_id: str
    version: str
    change_log: str
    is_published: bool
    published_at: datetime | None = None
    created_at: datetime


class ModelVersionCreateRequest(BaseModel):
    version: str = Field(..., min_length=1, max_length=32)
    change_log: str = ''
    previous_version: str | None = None


class PaginatedModelResponse(BaseModel):
    items: list[ModelResponse]
    total: int
    offset: int
    limit: int
