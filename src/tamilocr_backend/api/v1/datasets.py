# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from tamilocr_backend.api.dependencies import get_current_user, get_dataset_service
from tamilocr_backend.application.dataset.schemas import (
    AnnotationImportResponse,
    DatasetCreateRequest,
    DatasetResponse,
    DatasetUpdateRequest,
    DatasetVersionCreateRequest,
    DatasetVersionResponse,
    PaginatedDatasetResponse,
)
from tamilocr_backend.application.dataset.service import DatasetService
from tamilocr_backend.domain.entities.user import UserEntity

router = APIRouter(prefix='/datasets', tags=['datasets'])


@router.get(
    '',
    response_model=PaginatedDatasetResponse,
    description='List datasets with pagination and optional category filter.',
)
async def list_datasets(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    category: str | None = None,
    dataset_service: DatasetService = Depends(get_dataset_service),
) -> PaginatedDatasetResponse:
    return await dataset_service.list_datasets(offset=offset, limit=limit, category=category)


@router.post(
    '',
    response_model=DatasetResponse,
    status_code=status.HTTP_201_CREATED,
    description='Register a new dataset with metadata.',
)
async def create_dataset(
    request: DatasetCreateRequest,
    current_user: UserEntity = Depends(get_current_user),
    dataset_service: DatasetService = Depends(get_dataset_service),
) -> DatasetResponse:
    return await dataset_service.create_dataset(request, owner_id=current_user.id)


@router.get('/{dataset_id}', response_model=DatasetResponse, description='Get dataset details by ID.')
async def get_dataset(
    dataset_id: str,
    dataset_service: DatasetService = Depends(get_dataset_service),
) -> DatasetResponse:
    return await dataset_service.get_dataset(dataset_id)


@router.put('/{dataset_id}', response_model=DatasetResponse, description='Update dataset metadata.')
async def update_dataset(
    dataset_id: str,
    request: DatasetUpdateRequest,
    dataset_service: DatasetService = Depends(get_dataset_service),
) -> DatasetResponse:
    return await dataset_service.update_dataset(dataset_id, request)


@router.get(
    '/{dataset_id}/versions', response_model=list[DatasetVersionResponse], description='List all versions of a dataset.'
)
async def list_dataset_versions(
    dataset_id: str,
    dataset_service: DatasetService = Depends(get_dataset_service),
) -> list[DatasetVersionResponse]:
    return await dataset_service.list_versions(dataset_id)


@router.post(
    '/{dataset_id}/versions',
    response_model=DatasetVersionResponse,
    status_code=status.HTTP_201_CREATED,
    description='Create a new version for a dataset.',
)
async def create_dataset_version(
    dataset_id: str,
    request: DatasetVersionCreateRequest,
    _current_user: UserEntity = Depends(get_current_user),
    dataset_service: DatasetService = Depends(get_dataset_service),
) -> DatasetVersionResponse:
    return await dataset_service.create_version(dataset_id, request)


@router.post(
    '/{dataset_id}/versions/{version}/publish',
    response_model=DatasetVersionResponse,
    description='Publish a dataset version, making it available for use in benchmarks.',
)
async def publish_dataset_version(
    dataset_id: str,
    version: str,
    _current_user: UserEntity = Depends(get_current_user),
    dataset_service: DatasetService = Depends(get_dataset_service),
) -> DatasetVersionResponse:
    return await dataset_service.publish_version(dataset_id, version)


@router.post(
    '/{dataset_id}/import',
    response_model=AnnotationImportResponse,
    status_code=status.HTTP_201_CREATED,
    description='Import an image annotation into a dataset.',
)
async def import_annotation(
    dataset_id: str,
    image: UploadFile = File(..., description='Image file to import'),
    text: str = Form(..., description='Ground truth text for the image'),
    current_user: UserEntity = Depends(get_current_user),
    dataset_service: DatasetService = Depends(get_dataset_service),
) -> AnnotationImportResponse:
    image_data = await image.read()
    return await dataset_service.import_annotation(
        dataset_id=dataset_id,
        image_data=image_data,
        image_filename=image.filename or 'image.png',
        text=text,
        owner_id=current_user.id,
    )
