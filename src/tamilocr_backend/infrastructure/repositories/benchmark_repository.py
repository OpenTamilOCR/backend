# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from sqlalchemy import select

from tamilocr_backend.domain.entities.benchmark import BenchmarkResultEntity, BenchmarkRunEntity
from tamilocr_backend.domain.repositories.benchmark_repository import (
    BenchmarkResultRepository,
    BenchmarkRunRepository,
)
from tamilocr_backend.domain.value_objects.metrics import BenchmarkMetrics
from tamilocr_backend.infrastructure.database.models.benchmark import (
    BenchmarkResultModel,
    BenchmarkRunModel,
)
from tamilocr_backend.infrastructure.repositories.base import SQLBaseRepository


class SQLBenchmarkRunRepository(SQLBaseRepository[BenchmarkRunEntity, BenchmarkRunModel], BenchmarkRunRepository):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = BenchmarkRunModel

    async def get_by_model_and_dataset(self, model_id: str, dataset_id: str) -> list[BenchmarkRunEntity]:
        result = await self.session.execute(
            select(BenchmarkRunModel)
            .where(
                BenchmarkRunModel.model_id == model_id,
                BenchmarkRunModel.dataset_id == dataset_id,
            )
            .order_by(BenchmarkRunModel.created_at.desc())
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    def _from_model(self, model: BenchmarkRunModel) -> BenchmarkRunEntity:
        return BenchmarkRunEntity(
            id=model.id,
            model_id=model.model_id,
            model_version=model.model_version,
            dataset_id=model.dataset_id,
            dataset_version=model.dataset_version,
            engine=model.engine,
            engine_version=model.engine_version,
            configuration=model.configuration,
            environment=model.environment,
            reproducibility_seed=model.reproducibility_seed,
            started_at=model.started_at,
            completed_at=model.completed_at,
            duration_seconds=model.duration_seconds,
            status=model.status,
            error_message=model.error_message,
            created_at=model.created_at,
        )


class SQLBenchmarkResultRepository(
    SQLBaseRepository[BenchmarkResultEntity, BenchmarkResultModel], BenchmarkResultRepository
):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = BenchmarkResultModel

    async def get_by_model(self, model_id: str, limit: int = 20) -> list[BenchmarkResultEntity]:
        result = await self.session.execute(
            select(BenchmarkResultModel)
            .where(BenchmarkResultModel.model_id == model_id)
            .order_by(BenchmarkResultModel.created_at.desc())
            .limit(limit)
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    async def get_leaderboard(
        self,
        dataset_id: str,
        metric: str = 'cer',  # noqa: ARG002
        limit: int = 20,  # noqa: ARG002
    ) -> list[BenchmarkResultEntity]:
        result = await self.session.execute(
            select(BenchmarkResultModel)
            .where(BenchmarkResultModel.dataset_id == dataset_id)
            .order_by(BenchmarkResultModel.created_at.desc())
            .limit(limit)
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    def _from_model(self, model: BenchmarkResultModel) -> BenchmarkResultEntity:
        return BenchmarkResultEntity(
            id=model.id,
            run_id=model.run_id,
            model_id=model.model_id,
            model_version=model.model_version,
            dataset_id=model.dataset_id,
            dataset_version=model.dataset_version,
            engine=model.engine,
            engine_version=model.engine_version,
            overall=BenchmarkMetrics(**model.overall) if model.overall else BenchmarkMetrics(),
            by_document_type=model.by_document_type or {},
            by_quality=model.by_quality or {},
            by_font=model.by_font or {},
            detailed_results=model.detailed_results or {},
            environment=model.environment or {},
            duration_seconds=model.duration_seconds,
            created_at=model.created_at,
        )
