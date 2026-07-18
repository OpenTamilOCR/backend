# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime
from typing import Any

from tamilocr_backend.config.constants import JobStatus, JobType
from tamilocr_backend.domain.value_objects.base import BaseEntity


class JobEntity(BaseEntity):
    job_type: JobType
    status: JobStatus = JobStatus.PENDING
    payload: dict[str, Any] = {}
    result: dict[str, Any] | None = None
    error_message: str | None = None
    progress: float = 0.0
    progress_message: str = ''
    priority: int = 0
    max_retries: int = 3
    retry_count: int = 0
    owner_id: str | None = None
    celery_task_id: str | None = None
    scheduled_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
