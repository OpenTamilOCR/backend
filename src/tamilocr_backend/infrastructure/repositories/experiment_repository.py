# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from tamilocr_backend.domain.entities.experiment import ExperimentEntity
from tamilocr_backend.domain.repositories.experiment_repository import ExperimentRepository
from tamilocr_backend.infrastructure.database.models.experiment import ExperimentModel
from tamilocr_backend.infrastructure.repositories.base import SQLBaseRepository


class SQLExperimentRepository(SQLBaseRepository[ExperimentEntity, ExperimentModel], ExperimentRepository):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = ExperimentModel

    def _from_model(self, model: ExperimentModel) -> ExperimentEntity:
        return ExperimentEntity(
            id=model.id,
            name=model.name,
            description=model.description,
            hypothesis=model.hypothesis,
            status=model.status,
            experiment_type=model.experiment_type,
            dataset_id=model.dataset_id,
            dataset_version=model.dataset_version,
            model_id=model.model_id,
            configuration=model.configuration,
            hyperparameters=model.hyperparameters,
            environment=model.environment,
            results=model.results,
            metrics=model.metrics,
            analysis=model.analysis,
            conclusion=model.conclusion,
            tags=model.tags,
            owner_id=model.owner_id,
            created_at=model.created_at,
            updated_at=model.updated_at,
            completed_at=model.completed_at,
        )

    async def list_by_owner(
        self, owner_id: str, offset: int = 0, limit: int = 20
    ) -> tuple[list[ExperimentEntity], int]:
        return await self.list(filters={'owner_id': owner_id}, sort='created_at:desc', offset=offset, limit=limit)

    async def list_by_status(self, status: str, offset: int = 0, limit: int = 20) -> tuple[list[ExperimentEntity], int]:
        return await self.list(filters={'status': status}, sort='created_at:desc', offset=offset, limit=limit)
