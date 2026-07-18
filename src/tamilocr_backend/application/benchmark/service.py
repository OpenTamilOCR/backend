# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime

from tamilocr_backend.application.benchmark.schemas import (
    BenchmarkResultResponse,
    BenchmarkRunResponse,
    LeaderboardEntryResponse,
    PaginatedBenchmarkResultResponse,
)
from tamilocr_backend.config.constants import JobStatus, JobType
from tamilocr_backend.domain.entities.benchmark import BenchmarkResultEntity, BenchmarkRunEntity
from tamilocr_backend.domain.entities.job import JobEntity
from tamilocr_backend.domain.repositories.benchmark_repository import (
    BenchmarkResultRepository,
    BenchmarkRunRepository,
)
from tamilocr_backend.domain.repositories.job_repository import JobRepository
from tamilocr_backend.domain.value_objects.metrics import BenchmarkMetrics
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.shared.exceptions import NotFoundError
from tamilocr_backend.shared.utils import generate_id

logger = get_logger(__name__)


class BenchmarkService:
    def __init__(
        self,
        run_repo: BenchmarkRunRepository,
        result_repo: BenchmarkResultRepository,
        job_repo: JobRepository,
    ) -> None:
        self._run_repo = run_repo
        self._result_repo = result_repo
        self._job_repo = job_repo

    async def list_results(
        self, offset: int = 0, limit: int = 20, model_id: str | None = None
    ) -> PaginatedBenchmarkResultResponse:
        filters: dict[str, object] = {}
        if model_id:
            filters['model_id'] = model_id

        results, total = await self._result_repo.list(filters=filters, offset=offset, limit=limit)
        return PaginatedBenchmarkResultResponse(
            items=[self._result_to_response(r) for r in results],
            total=total,
            offset=offset,
            limit=limit,
        )

    async def get_leaderboard(
        self, dataset_id: str, metric: str = 'cer', limit: int = 20
    ) -> list[LeaderboardEntryResponse]:
        results = await self._result_repo.get_leaderboard(dataset_id=dataset_id, metric=metric, limit=limit)
        return [self._to_leaderboard_entry(r) for r in results]

    async def get_run(self, run_id: str) -> BenchmarkRunResponse:
        run = await self._run_repo.get(run_id)
        if not run:
            raise NotFoundError(message='Benchmark run not found')
        return self._run_to_response(run)

    async def create_run(
        self,
        model_id: str,
        model_version: str,
        dataset_id: str,
        dataset_version: str,
        engine: str,
        engine_version: str,
        owner_id: str | None = None,
    ) -> BenchmarkRunResponse:
        now = datetime.now(UTC)
        run = BenchmarkRunEntity(
            id=generate_id(),
            model_id=model_id,
            model_version=model_version,
            dataset_id=dataset_id,
            dataset_version=dataset_version,
            engine=engine,
            engine_version=engine_version,
            started_at=now,
            status='pending',
            created_at=now,
        )
        created_run = await self._run_repo.create(run)

        job = JobEntity(
            id=generate_id(),
            job_type=JobType.BENCHMARK,
            status=JobStatus.PENDING,
            payload={
                'run_id': created_run.id,
                'model_id': model_id,
                'dataset_id': dataset_id,
            },
            owner_id=owner_id,
            priority=0,
            created_at=now,
            updated_at=now,
        )
        created_job = await self._job_repo.create(job)

        from tamilocr_backend.workers.tasks.benchmark import benchmark_task

        benchmark_task.delay(
            job_id=created_job.id,
            run_id=created_run.id,
            model_id=model_id,
            dataset_id=dataset_id,
            engine=engine,
            engine_version=engine_version,
        )

        logger.info(
            'Benchmark run created and dispatched',
            run_id=created_run.id,
            job_id=created_job.id,
        )
        return self._run_to_response(created_run)

    @staticmethod
    def _result_to_response(entity: BenchmarkResultEntity) -> BenchmarkResultResponse:
        return BenchmarkResultResponse(
            id=entity.id,
            run_id=entity.run_id,
            model_id=entity.model_id,
            model_version=entity.model_version,
            dataset_id=entity.dataset_id,
            dataset_version=entity.dataset_version,
            engine=entity.engine,
            engine_version=entity.engine_version,
            overall=entity.overall.model_dump() if entity.overall else {},
            duration_seconds=entity.duration_seconds,
            created_at=entity.created_at,
        )

    @staticmethod
    def _run_to_response(entity: BenchmarkRunEntity) -> BenchmarkRunResponse:
        return BenchmarkRunResponse(
            id=entity.id,
            model_id=entity.model_id,
            model_version=entity.model_version,
            dataset_id=entity.dataset_id,
            dataset_version=entity.dataset_version,
            engine=entity.engine,
            engine_version=entity.engine_version,
            status=entity.status,
            duration_seconds=entity.duration_seconds,
            error_message=entity.error_message,
            started_at=entity.started_at,
            completed_at=entity.completed_at,
            created_at=entity.created_at,
        )

    @staticmethod
    def _to_leaderboard_entry(entity: BenchmarkResultEntity) -> LeaderboardEntryResponse:
        metrics = entity.overall or BenchmarkMetrics()
        return LeaderboardEntryResponse(
            model_id=entity.model_id,
            model_version=entity.model_version,
            engine=entity.engine,
            overall_cer=metrics.cer,
            overall_wer=metrics.wer,
            overall_accuracy=metrics.accuracy,
            dataset_id=entity.dataset_id,
            dataset_version=entity.dataset_version,
            created_at=entity.created_at,
        )
