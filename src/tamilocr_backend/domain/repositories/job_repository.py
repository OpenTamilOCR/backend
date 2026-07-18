# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from abc import abstractmethod

from tamilocr_backend.config.constants import JobStatus, JobType
from tamilocr_backend.domain.entities.job import JobEntity
from tamilocr_backend.domain.repositories.base import Repository


class JobRepository(Repository[JobEntity]):
    @abstractmethod
    async def get_by_celery_task_id(self, celery_task_id: str) -> JobEntity | None: ...

    @abstractmethod
    async def list_by_status(self, status: JobStatus) -> list[JobEntity]: ...

    @abstractmethod
    async def list_by_type(self, job_type: JobType) -> list[JobEntity]: ...
