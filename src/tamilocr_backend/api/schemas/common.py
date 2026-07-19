# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime
from typing import TypeVar

from pydantic import BaseModel, Field

T = TypeVar('T')


class MetaSchema(BaseModel):
    request_id: str = ''
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class PaginationSchema(BaseModel):
    cursor: str | None = None
    has_more: bool = False
    page_size: int = 20


class DataResponse[T](BaseModel):
    data: T
    meta: MetaSchema = Field(default_factory=MetaSchema)


class ListResponse[T](BaseModel):
    data: list[T]
    meta: MetaSchema = Field(default_factory=MetaSchema)
    pagination: PaginationSchema = Field(default_factory=PaginationSchema)


class ErrorDetailSchema(BaseModel):
    code: str
    message: str
    detail: str | None = None
    field: str | None = None


class ErrorResponse(BaseModel):
    errors: list[ErrorDetailSchema]
    meta: MetaSchema = Field(default_factory=MetaSchema)


class HealthSchema(BaseModel):
    status: str = 'healthy'
    version: str = '0.1.0'
    uptime_seconds: float = 0.0
    database: str = 'unknown'
    redis: str = 'unknown'
    storage: str = 'unknown'
    celery_worker: str = 'unknown'
    celery_beat: str = 'unknown'
    search: str = 'unknown'
