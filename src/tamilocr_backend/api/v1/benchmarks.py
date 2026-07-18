# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from tamilocr_backend.api.dependencies import get_benchmark_service, get_current_user
from tamilocr_backend.application.benchmark.schemas import (
    BenchmarkRunCreateRequest,
    BenchmarkRunResponse,
    LeaderboardEntryResponse,
    PaginatedBenchmarkResultResponse,
)
from tamilocr_backend.application.benchmark.service import BenchmarkService
from tamilocr_backend.domain.entities.user import UserEntity

router = APIRouter(prefix='/benchmarks', tags=['benchmarks'])


@router.post(
    '/runs',
    response_model=BenchmarkRunResponse,
    status_code=status.HTTP_201_CREATED,
    description='Create a new benchmark run and dispatch it for async processing.',
)
async def create_benchmark_run(
    request: BenchmarkRunCreateRequest,
    current_user: UserEntity = Depends(get_current_user),
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
) -> BenchmarkRunResponse:
    return await benchmark_service.create_run(
        model_id=request.model_id,
        model_version=request.model_version,
        dataset_id=request.dataset_id,
        dataset_version=request.dataset_version,
        engine=request.engine,
        engine_version=request.engine_version,
        owner_id=current_user.id,
    )


@router.get(
    '/results',
    response_model=PaginatedBenchmarkResultResponse,
    description='List benchmark results with pagination and optional model filter.',
)
async def list_benchmark_results(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    model_id: str | None = None,
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
) -> PaginatedBenchmarkResultResponse:
    return await benchmark_service.list_results(offset=offset, limit=limit, model_id=model_id)


@router.get('/runs/{run_id}', response_model=BenchmarkRunResponse, description='Get a specific benchmark run by ID.')
async def get_benchmark_run(
    run_id: str,
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
) -> BenchmarkRunResponse:
    return await benchmark_service.get_run(run_id)


@router.get(
    '/leaderboard',
    response_model=list[LeaderboardEntryResponse],
    description='Get leaderboard for a dataset, sorted by metric.',
)
async def get_leaderboard(
    dataset_id: str = Query(..., description='Dataset ID to filter leaderboard'),
    metric: str = Query('cer', description='Metric to sort by'),
    limit: int = Query(20, ge=1, le=100),
    benchmark_service: BenchmarkService = Depends(get_benchmark_service),
) -> list[LeaderboardEntryResponse]:
    return await benchmark_service.get_leaderboard(dataset_id=dataset_id, metric=metric, limit=limit)
