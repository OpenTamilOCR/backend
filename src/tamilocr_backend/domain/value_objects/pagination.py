# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import Any, TypeVar

from pydantic import BaseModel, Field

from tamilocr_backend.config.constants import PAGINATION_DEFAULT_PAGE_SIZE, PAGINATION_MAX_PAGE_SIZE

T = TypeVar('T')


class PaginationParams(BaseModel):
    page_size: int = Field(default=PAGINATION_DEFAULT_PAGE_SIZE, ge=1, le=PAGINATION_MAX_PAGE_SIZE)
    cursor: str | None = None
    offset: int | None = None
    sort: str | None = None
    fields: str | None = None
    q: str | None = None


class PaginatedResult[T](BaseModel):
    data: list[T]
    pagination: dict[str, Any] = Field(default_factory=dict)
    meta: dict[str, Any] = Field(default_factory=dict)
