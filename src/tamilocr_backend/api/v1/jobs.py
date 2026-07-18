# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from tamilocr_backend.api.dependencies import get_current_user, get_job_service
from tamilocr_backend.application.job.schemas import JobResponse, PaginatedJobResponse
from tamilocr_backend.application.job.service import JobService
from tamilocr_backend.domain.entities.user import UserEntity

router = APIRouter(prefix='/jobs', tags=['jobs'])


@router.get('', response_model=PaginatedJobResponse, description='List async jobs owned by the current user.')
async def list_jobs(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: UserEntity = Depends(get_current_user),
    job_service: JobService = Depends(get_job_service),
) -> PaginatedJobResponse:
    return await job_service.list_jobs(offset=offset, limit=limit, owner_id=current_user.id)


@router.get('/{job_id}', response_model=JobResponse, description='Get job status and result by ID.')
async def get_job(
    job_id: str,
    job_service: JobService = Depends(get_job_service),
) -> JobResponse:
    return await job_service.get_job(job_id)
