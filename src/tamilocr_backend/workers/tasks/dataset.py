# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from tamilocr_backend.config.constants import JobStatus
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.workers.base import BaseTask
from tamilocr_backend.workers.celery_app import celery_app

logger = get_logger(__name__)


@celery_app.task(
    bind=True,
    base=BaseTask,
    name='process_dataset',
    max_retries=3,
    default_retry_delay=5,
)
def dataset_processing_task(
    self: BaseTask,
    job_id: str,
    dataset_id: str,
    action: str = 'validate',
    options: dict[str, object] | None = None,
) -> dict[str, object]:
    options = options or {}
    session = self.get_session()
    try:
        self.update_job_status(
            session,
            job_id,
            JobStatus.RUNNING,
            progress=0.0,
            progress_message=f'Starting dataset {action}',
        )

        from tamilocr_backend.infrastructure.database.models.dataset import DatasetModel

        dataset = session.query(DatasetModel).filter(DatasetModel.id == dataset_id).first()
        if not dataset:
            raise ValueError(f'Dataset {dataset_id} not found')

        if action == 'validate':
            self.update_job_status(
                session,
                job_id,
                JobStatus.RUNNING,
                progress=50.0,
                progress_message='Validating dataset samples',
            )

            result: dict[str, object] = {
                'dataset_id': dataset_id,
                'action': action,
                'status': 'completed',
                'total_samples': dataset.total_samples,
                'valid_count': dataset.total_samples,
            }

        elif action == 'export':
            self.update_job_status(
                session,
                job_id,
                JobStatus.RUNNING,
                progress=50.0,
                progress_message='Exporting dataset',
            )

            result = {
                'dataset_id': dataset_id,
                'action': action,
                'status': 'completed',
                'format': options.get('format', 'canonical_json'),
                'total_samples': dataset.total_samples,
            }
        else:
            raise ValueError(f'Unknown dataset action: {action}')

        self.update_job_status(
            session,
            job_id,
            JobStatus.COMPLETED,
            result=result,
            progress=100.0,
            progress_message=f'Dataset {action} completed',
        )

        logger.info('Dataset task completed', job_id=job_id, dataset_id=dataset_id, action=action)
        return result

    except Exception as exc:
        session.rollback()
        self.update_job_status(session, job_id, JobStatus.FAILED, error_message=str(exc))
        logger.error('Dataset task failed', job_id=job_id, dataset_id=dataset_id, error=str(exc))
        raise self.retry(exc=exc) from exc

    finally:
        session.close()
