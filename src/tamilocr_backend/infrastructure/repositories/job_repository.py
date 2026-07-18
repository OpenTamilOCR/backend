# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from sqlalchemy import select

from tamilocr_backend.config.constants import JobStatus, JobType
from tamilocr_backend.domain.entities.job import JobEntity
from tamilocr_backend.domain.repositories.job_repository import JobRepository
from tamilocr_backend.infrastructure.database.models.job import JobModel
from tamilocr_backend.infrastructure.repositories.base import SQLBaseRepository


class SQLJobRepository(SQLBaseRepository[JobEntity, JobModel], JobRepository):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = JobModel

    async def get_by_celery_task_id(self, celery_task_id: str) -> JobEntity | None:
        result = await self.session.execute(select(JobModel).where(JobModel.celery_task_id == celery_task_id))
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    async def list_by_status(self, status: JobStatus) -> list[JobEntity]:
        result = await self.session.execute(
            select(JobModel).where(JobModel.status == status.value).order_by(JobModel.created_at.desc())
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    async def list_by_type(self, job_type: JobType) -> list[JobEntity]:
        result = await self.session.execute(
            select(JobModel).where(JobModel.job_type == job_type.value).order_by(JobModel.created_at.desc())
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    def _from_model(self, model: JobModel) -> JobEntity:
        return JobEntity(
            id=model.id,
            job_type=model.job_type,
            status=model.status,
            payload=model.payload,
            result=model.result,
            error_message=model.error_message,
            progress=model.progress,
            progress_message=model.progress_message,
            priority=model.priority,
            max_retries=model.max_retries,
            retry_count=model.retry_count,
            owner_id=model.owner_id,
            celery_task_id=model.celery_task_id,
            scheduled_at=model.scheduled_at,
            started_at=model.started_at,
            completed_at=model.completed_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
