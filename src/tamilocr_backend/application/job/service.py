# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from tamilocr_backend.application.job.schemas import JobResponse, PaginatedJobResponse
from tamilocr_backend.domain.entities.job import JobEntity
from tamilocr_backend.domain.repositories.job_repository import JobRepository
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.shared.exceptions import NotFoundError
from tamilocr_backend.shared.utils import generate_id

logger = get_logger(__name__)


class JobService:
    def __init__(self, job_repo: JobRepository) -> None:
        self._job_repo = job_repo

    async def create_job(
        self, job_type: str, status: str, owner_id: str | None = None, payload: dict[str, Any] | None = None
    ) -> JobResponse:
        job = JobEntity(
            id=generate_id(),
            job_type=job_type,
            status=status,
            payload=payload or {},
            owner_id=owner_id,
            priority=0,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        created = await self._job_repo.create(job)
        return self._to_response(created)

    async def get_job(self, job_id: str) -> JobResponse:
        job = await self._job_repo.get(job_id)
        if not job:
            raise NotFoundError(message='Job not found')
        return self._to_response(job)

    async def list_jobs(self, offset: int = 0, limit: int = 20, owner_id: str | None = None) -> PaginatedJobResponse:
        filters: dict[str, Any] = {}
        if owner_id:
            filters['owner_id'] = owner_id

        jobs, total = await self._job_repo.list(filters=filters, offset=offset, limit=limit)
        return PaginatedJobResponse(
            items=[self._to_response(j) for j in jobs],
            total=total,
            offset=offset,
            limit=limit,
        )

    @staticmethod
    def _to_response(entity: JobEntity) -> JobResponse:
        return JobResponse(
            id=entity.id,
            job_type=entity.job_type.value if hasattr(entity.job_type, 'value') else entity.job_type,
            status=entity.status.value if hasattr(entity.status, 'value') else entity.status,
            progress=entity.progress,
            progress_message=entity.progress_message,
            error_message=entity.error_message,
            owner_id=entity.owner_id,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            completed_at=entity.completed_at,
        )
