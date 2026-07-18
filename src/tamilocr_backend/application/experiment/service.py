# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime

from tamilocr_backend.application.experiment.schemas import (
    ExperimentCreateRequest,
    ExperimentResponse,
    ExperimentUpdateRequest,
    PaginatedExperimentResponse,
)
from tamilocr_backend.domain.entities.experiment import ExperimentEntity
from tamilocr_backend.domain.repositories.experiment_repository import ExperimentRepository
from tamilocr_backend.shared.exceptions import ForbiddenError, NotFoundError


class ExperimentService:
    def __init__(self, experiment_repo: ExperimentRepository) -> None:
        self._repo = experiment_repo

    async def create_experiment(self, request: ExperimentCreateRequest, owner_id: str) -> ExperimentResponse:
        now = datetime.now(UTC)
        entity = ExperimentEntity(
            name=request.name,
            description=request.description,
            hypothesis=request.hypothesis,
            status='proposed',
            experiment_type=request.experiment_type,
            dataset_id=request.dataset_id,
            dataset_version=request.dataset_version,
            model_id=request.model_id,
            configuration=request.configuration,
            hyperparameters=request.hyperparameters,
            environment=request.environment,
            tags=request.tags,
            owner_id=owner_id,
            created_at=now,
            updated_at=now,
        )
        result = await self._repo.create(entity)
        return self._to_response(result)

    async def get_experiment(self, experiment_id: str) -> ExperimentResponse:
        entity = await self._repo.get(experiment_id)
        if entity is None:
            raise NotFoundError(f'Experiment {experiment_id} not found')
        return self._to_response(entity)

    async def update_experiment(
        self, experiment_id: str, request: ExperimentUpdateRequest, current_user_id: str
    ) -> ExperimentResponse:
        entity = await self._repo.get(experiment_id)
        if entity is None:
            raise NotFoundError(f'Experiment {experiment_id} not found')
        if entity.owner_id != current_user_id:
            raise ForbiddenError('Only the owner can update this experiment')

        update_data = request.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            if value is not None:
                setattr(entity, key, value)
        entity.updated_at = datetime.now(UTC)
        if entity.status in ('completed', 'failed', 'cancelled') and entity.completed_at is None:
            entity.completed_at = datetime.now(UTC)

        result = await self._repo.update(entity)
        return self._to_response(result)

    async def list_experiments(
        self,
        owner_id: str | None = None,
        status: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> PaginatedExperimentResponse:
        if owner_id:
            items, total = await self._repo.list_by_owner(owner_id, offset=offset, limit=limit)
        elif status:
            items, total = await self._repo.list_by_status(status, offset=offset, limit=limit)
        else:
            items, total = await self._repo.list(offset=offset, limit=limit, sort='created_at:desc')
        return PaginatedExperimentResponse(
            items=[self._to_response(i) for i in items],
            total=total,
            offset=offset,
            limit=limit,
        )

    async def delete_experiment(self, experiment_id: str, current_user_id: str) -> None:
        entity = await self._repo.get(experiment_id)
        if entity is None:
            raise NotFoundError(f'Experiment {experiment_id} not found')
        if entity.owner_id != current_user_id:
            raise ForbiddenError('Only the owner can delete this experiment')
        await self._repo.delete(experiment_id)

    def _to_response(self, entity: ExperimentEntity) -> ExperimentResponse:
        return ExperimentResponse(
            id=entity.id,
            name=entity.name,
            description=entity.description,
            hypothesis=entity.hypothesis,
            status=entity.status,
            experiment_type=entity.experiment_type,
            dataset_id=entity.dataset_id,
            dataset_version=entity.dataset_version,
            model_id=entity.model_id,
            configuration=entity.configuration,
            hyperparameters=entity.hyperparameters,
            environment=entity.environment,
            results=entity.results,
            metrics=entity.metrics,
            analysis=entity.analysis,
            conclusion=entity.conclusion,
            tags=entity.tags,
            owner_id=entity.owner_id,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            completed_at=entity.completed_at,
        )
