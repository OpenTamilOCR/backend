# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class JobResponse(BaseModel):
    id: str
    job_type: str
    status: str
    progress: float
    progress_message: str
    error_message: str | None = None
    owner_id: str | None = None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None


class PaginatedJobResponse(BaseModel):
    items: list[JobResponse]
    total: int
    offset: int
    limit: int
