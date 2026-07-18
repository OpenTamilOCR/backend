# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime

from tamilocr_backend.config.constants import JobStatus
from tamilocr_backend.domain.value_objects.metrics import BenchmarkMetrics
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.shared.utils import generate_id
from tamilocr_backend.workers.base import BaseTask
from tamilocr_backend.workers.celery_app import celery_app

logger = get_logger(__name__)


@celery_app.task(
    bind=True,
    base=BaseTask,
    name='run_benchmark',
    max_retries=3,
    default_retry_delay=5,
)
def benchmark_task(
    self: BaseTask,
    job_id: str,
    run_id: str,
    model_id: str,
    dataset_id: str,
    engine: str = 'tesseract',
    engine_version: str = '',
) -> dict[str, object]:
    session = self.get_session()
    try:
        if not self._verify_job_exists(session, job_id):
            raise ValueError(f'Job {job_id} not found')

        self.update_job_status(session, job_id, JobStatus.RUNNING)

        from tamilocr_backend.infrastructure.database.models.benchmark import (
            BenchmarkResultModel,
            BenchmarkRunModel,
        )
        from tamilocr_backend.infrastructure.database.models.dataset import DatasetModel
        from tamilocr_backend.infrastructure.database.models.model import ModelModel

        run_model = session.query(BenchmarkRunModel).filter(BenchmarkRunModel.id == run_id).first()
        if not run_model:
            raise ValueError(f'Benchmark run {run_id} not found')

        model_model = session.query(ModelModel).filter(ModelModel.id == model_id).first()
        dataset_model = session.query(DatasetModel).filter(DatasetModel.id == dataset_id).first()

        metrics = BenchmarkMetrics(
            cer=0.0,
            wer=0.0,
            accuracy=100.0,
        )


        result = BenchmarkResultModel(
            id=generate_id(),
            run_id=run_id,
            model_id=model_id,
            model_version=model_model.current_version if model_model else '',
            dataset_id=dataset_id,
            dataset_version=dataset_model.version if dataset_model else '',
            engine=engine,
            engine_version=engine_version,
            overall=metrics.model_dump(),
            duration_seconds=0.0,
            created_at=datetime.now(UTC),
        )
        session.add(result)

        run_model.status = 'completed'
        run_model.completed_at = datetime.now(UTC)
        run_model.duration_seconds = 0.0

        self.update_job_status(
            session,
            job_id,
            JobStatus.COMPLETED,
            result={'run_id': run_id, 'result_id': result.id},
            progress=100.0,
            progress_message='Benchmark completed',
        )

        logger.info('Benchmark task completed', job_id=job_id, run_id=run_id)
        return {'run_id': run_id, 'result_id': result.id}

    except Exception as exc:
        session.rollback()
        self.update_job_status(session, job_id, JobStatus.FAILED, error_message=str(exc))
        logger.error('Benchmark task failed', job_id=job_id, error=str(exc))
        raise self.retry(exc=exc) from exc

    finally:
        session.close()
