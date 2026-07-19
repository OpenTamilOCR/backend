# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from celery import Task
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from tamilocr_backend.config import get_settings
from tamilocr_backend.config.constants import JobStatus
from tamilocr_backend.infrastructure.logging.setup import get_logger

logger = get_logger(__name__)


class DatabaseSessionMixin:
    _sync_engine: object | None = None
    _sync_session_factory: object | None = None

    def get_session(self) -> Session:
        if self._sync_session_factory is None:
            settings = get_settings()
            self.__class__._sync_engine = create_engine(
                settings.database_url_sync,
                echo=False,
                pool_size=settings.database_pool_size,
                max_overflow=settings.database_max_overflow,
                pool_pre_ping=True,
                pool_use_lifo=True,
            )
            self.__class__._sync_session_factory = sessionmaker(bind=self._sync_engine)
        return self._sync_session_factory()


class BaseTask(DatabaseSessionMixin, Task):
    abstract = True
    autoretry_for: tuple = ()
    max_retries: int = 3
    default_retry_delay: int = 5

    def _verify_job_exists(self, session: Session, job_id: str) -> bool:
        try:
            from tamilocr_backend.infrastructure.database.models.job import JobModel

            job = session.query(JobModel).filter(JobModel.id == job_id).first()
            return job is not None
        except Exception:
            return False

    def update_job_status(
        self,
        session: Session,
        job_id: str,
        status: JobStatus,
        error_message: str | None = None,
        result: dict[str, object] | None = None,
        progress: float | None = None,
        progress_message: str | None = None,
    ) -> bool:
        try:
            from tamilocr_backend.infrastructure.database.models.job import JobModel

            job = session.query(JobModel).filter(JobModel.id == job_id).first()
            if not job:
                logger.error('Job not found for status update', job_id=job_id)
                return False

            job.status = status.value
            if status == JobStatus.RUNNING:
                job.started_at = datetime.now(UTC)
            if status in (JobStatus.COMPLETED, JobStatus.FAILED):
                job.completed_at = datetime.now(UTC)
            if error_message:
                job.error_message = error_message
            if result is not None:
                job.result = result
            if progress is not None:
                job.progress = progress
            if progress_message is not None:
                job.progress_message = progress_message

            session.commit()
            return True
        except Exception as e:
            session.rollback()
            logger.error('Failed to update job status', job_id=job_id, error=str(e))
            return False

    def on_failure(self, exc: Exception, task_id: str, args: tuple, kwargs: dict, einfo: object) -> None:
        job_id = args[0] if args else kwargs.get('job_id', 'unknown')
        logger.error(
            'Task failed',
            task_id=task_id,
            job_id=job_id,
            error=str(exc),
            task_name=self.name,
        )
        super().on_failure(exc, task_id, args, kwargs, einfo)

    def after_return(self, status: str, retval: Any, task_id: str, args: tuple, kwargs: dict, einfo: object) -> None:
        logger.info(
            'Task finished',
            task_id=task_id,
            status=status,
            task_name=self.name,
        )
        super().after_return(status, retval, task_id, args, kwargs, einfo)
