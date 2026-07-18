# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from tamilocr_backend.api.dependencies import (
    get_current_user,
    get_experiment_service,
    get_job_service,
)
from tamilocr_backend.application.experiment.schemas import (
    ExperimentCreateRequest,
    ExperimentResponse,
)
from tamilocr_backend.application.experiment.service import ExperimentService
from tamilocr_backend.application.job.service import JobService
from tamilocr_backend.config.constants import JobStatus, JobType
from tamilocr_backend.domain.entities.user import UserEntity

router = APIRouter(prefix='/training', tags=['training'])


@router.post(
    '/runs',
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    description='Start a new training run by creating an experiment and training job.',
)
async def start_training(
    model_id: str,
    dataset_id: str,
    current_user: UserEntity = Depends(get_current_user),
    experiment_service: ExperimentService = Depends(get_experiment_service),
    job_service: JobService = Depends(get_job_service),
) -> dict:
    from tamilocr_backend.infrastructure.logging.setup import get_logger as _get_logger

    exp = await experiment_service.create_experiment(
        ExperimentCreateRequest(
            name=f'Training {model_id[:8]} on {dataset_id[:8]}',
            experiment_type='training',
            model_id=model_id,
            dataset_id=dataset_id,
        ),
        owner_id=current_user.id,
    )

    job = await job_service.create_job(
        job_type=JobType.TRAINING.value,
        status=JobStatus.PENDING.value,
        owner_id=current_user.id,
        payload={'model_id': model_id, 'dataset_id': dataset_id},
    )

    try:
        from tamilocr_backend.workers.tasks.training import training_task

        training_task.delay(
            job_id=job.id,
            experiment_id=exp.id,
            model_id=model_id,
            dataset_id=dataset_id,
        )
    except Exception:
        _get_logger(__name__).warning('Failed to dispatch training task', job_id=job.id)

    return {
        'experiment_id': exp.id,
        'job_id': job.id,
        'status': 'pending',
    }


@router.post(
    '/runs/{experiment_id}/cancel',
    response_model=ExperimentResponse,
    description='Cancel a training run by setting the experiment status to cancelled.',
)
async def cancel_training(
    experiment_id: str,
    current_user: UserEntity = Depends(get_current_user),
    experiment_service: ExperimentService = Depends(get_experiment_service),
) -> ExperimentResponse:
    from tamilocr_backend.application.experiment.schemas import ExperimentUpdateRequest

    return await experiment_service.update_experiment(
        experiment_id,
        ExperimentUpdateRequest(status='cancelled'),
        current_user_id=current_user.id,
    )
