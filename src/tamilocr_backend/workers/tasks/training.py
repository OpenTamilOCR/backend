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
    name='train_model',
    max_retries=2,
    default_retry_delay=10,
    soft_time_limit=86400,
    time_limit=90000,
)
def training_task(
    self: BaseTask,
    job_id: str,
    model_id: str,
    dataset_id: str,
    experiment_id: str | None = None,
    hyperparameters: dict[str, object] | None = None,  # noqa: ARG001
) -> dict[str, object]:
    session = self.get_session()
    try:
        self.update_job_status(
            session,
            job_id,
            JobStatus.RUNNING,
            progress=0.0,
            progress_message='Initializing training',
        )

        from tamilocr_backend.infrastructure.database.models.model import ModelModel

        model_model = session.query(ModelModel).filter(ModelModel.id == model_id).first()
        if not model_model:
            raise ValueError(f'Model {model_id} not found')

        self.update_job_status(
            session,
            job_id,
            JobStatus.RUNNING,
            progress=10.0,
            progress_message='Preparing training data',
        )

        # TODO: Implement actual model training logic
        # This is a placeholder that will be replaced with real training
        # pipeline integration in a later phase
        result: dict[str, object] = {
            'model_id': model_id,
            'dataset_id': dataset_id,
            'experiment_id': experiment_id,
            'status': 'completed',
            'metrics': {
                'train_loss': 0.0,
                'val_loss': 0.0,
                'epochs': 0,
            },
        }

        self.update_job_status(
            session,
            job_id,
            JobStatus.COMPLETED,
            result=result,
            progress=100.0,
            progress_message='Training completed',
        )

        logger.info('Training task completed', job_id=job_id, model_id=model_id)
        return result

    except Exception as exc:
        session.rollback()
        self.update_job_status(session, job_id, JobStatus.FAILED, error_message=str(exc))
        logger.error('Training task failed', job_id=job_id, model_id=model_id, error=str(exc))
        raise self.retry(exc=exc) from exc

    finally:
        session.close()
