# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from tamilocr_backend.api.dependencies import get_current_user, get_model_service
from tamilocr_backend.application.model.schemas import (
    ModelCreateRequest,
    ModelResponse,
    ModelUpdateRequest,
    ModelVersionCreateRequest,
    ModelVersionResponse,
    PaginatedModelResponse,
)
from tamilocr_backend.application.model.service import ModelService
from tamilocr_backend.domain.entities.user import UserEntity

router = APIRouter(prefix='/models', tags=['models'])


@router.get(
    '', response_model=PaginatedModelResponse, description='List models with pagination and optional engine filter.'
)
async def list_models(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    engine: str | None = None,
    model_service: ModelService = Depends(get_model_service),
) -> PaginatedModelResponse:
    return await model_service.list_models(offset=offset, limit=limit, engine=engine)


@router.post(
    '',
    response_model=ModelResponse,
    status_code=status.HTTP_201_CREATED,
    description='Register a new OCR model with metadata.',
)
async def create_model(
    request: ModelCreateRequest,
    current_user: UserEntity = Depends(get_current_user),
    model_service: ModelService = Depends(get_model_service),
) -> ModelResponse:
    return await model_service.create_model(request, owner_id=current_user.id)


@router.get('/{model_id}', response_model=ModelResponse, description='Get model details by ID.')
async def get_model(
    model_id: str,
    model_service: ModelService = Depends(get_model_service),
) -> ModelResponse:
    return await model_service.get_model(model_id)


@router.put('/{model_id}', response_model=ModelResponse, description='Update model metadata.')
async def update_model(
    model_id: str,
    request: ModelUpdateRequest,
    model_service: ModelService = Depends(get_model_service),
) -> ModelResponse:
    return await model_service.update_model(model_id, request)


@router.get(
    '/{model_id}/versions', response_model=list[ModelVersionResponse], description='List all versions of a model.'
)
async def list_model_versions(
    model_id: str,
    model_service: ModelService = Depends(get_model_service),
) -> list[ModelVersionResponse]:
    return await model_service.list_versions(model_id)


@router.post(
    '/{model_id}/versions',
    response_model=ModelVersionResponse,
    status_code=status.HTTP_201_CREATED,
    description='Create a new version for a model.',
)
async def create_model_version(
    model_id: str,
    request: ModelVersionCreateRequest,
    _current_user: UserEntity = Depends(get_current_user),
    model_service: ModelService = Depends(get_model_service),
) -> ModelVersionResponse:
    return await model_service.create_version(model_id, request)


@router.post(
    '/{model_id}/versions/{version}/publish',
    response_model=ModelVersionResponse,
    description='Publish a model version, making it available for benchmarks.',
)
async def publish_model_version(
    model_id: str,
    version: str,
    _current_user: UserEntity = Depends(get_current_user),
    model_service: ModelService = Depends(get_model_service),
) -> ModelVersionResponse:
    return await model_service.publish_version(model_id, version)
