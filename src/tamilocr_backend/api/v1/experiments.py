# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from tamilocr_backend.api.dependencies import (
    get_current_user,
    get_experiment_service,
)
from tamilocr_backend.application.experiment.schemas import (
    ExperimentCreateRequest,
    ExperimentResponse,
    ExperimentUpdateRequest,
    PaginatedExperimentResponse,
)
from tamilocr_backend.application.experiment.service import ExperimentService
from tamilocr_backend.domain.entities.user import UserEntity

router = APIRouter(prefix='/experiments', tags=['experiments'])


@router.get(
    '',
    response_model=PaginatedExperimentResponse,
    description='List experiments with pagination, optional owner_id or status filter.',
)
async def list_experiments(
    owner_id: str | None = Query(None, description='Filter by owner user ID'),
    status: str | None = Query(None, description='Filter by status (proposed/running/completed/failed/cancelled)'),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    experiment_service: ExperimentService = Depends(get_experiment_service),
) -> PaginatedExperimentResponse:
    return await experiment_service.list_experiments(owner_id=owner_id, status=status, offset=offset, limit=limit)


@router.post(
    '',
    response_model=ExperimentResponse,
    status_code=status.HTTP_201_CREATED,
    description='Create a new experiment (e.g. OCR, benchmark, training).',
)
async def create_experiment(
    request: ExperimentCreateRequest,
    current_user: UserEntity = Depends(get_current_user),
    experiment_service: ExperimentService = Depends(get_experiment_service),
) -> ExperimentResponse:
    return await experiment_service.create_experiment(request, owner_id=current_user.id)


@router.get('/{experiment_id}', response_model=ExperimentResponse, description='Get experiment details by ID.')
async def get_experiment(
    experiment_id: str,
    experiment_service: ExperimentService = Depends(get_experiment_service),
) -> ExperimentResponse:
    return await experiment_service.get_experiment(experiment_id)


@router.put(
    '/{experiment_id}', response_model=ExperimentResponse, description='Update experiment metadata, status, or results.'
)
async def update_experiment(
    experiment_id: str,
    request: ExperimentUpdateRequest,
    current_user: UserEntity = Depends(get_current_user),
    experiment_service: ExperimentService = Depends(get_experiment_service),
) -> ExperimentResponse:
    return await experiment_service.update_experiment(experiment_id, request, current_user_id=current_user.id)


@router.delete(
    '/{experiment_id}', status_code=status.HTTP_204_NO_CONTENT, description='Delete an experiment (owner only).'
)
async def delete_experiment(
    experiment_id: str,
    current_user: UserEntity = Depends(get_current_user),
    experiment_service: ExperimentService = Depends(get_experiment_service),
) -> None:
    await experiment_service.delete_experiment(experiment_id, current_user_id=current_user.id)
