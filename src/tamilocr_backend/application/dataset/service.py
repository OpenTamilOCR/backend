# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from tamilocr_backend.application.dataset.schemas import (
    AnnotationImportResponse,
    DatasetCreateRequest,
    DatasetResponse,
    DatasetUpdateRequest,
    DatasetVersionCreateRequest,
    DatasetVersionResponse,
    PaginatedDatasetResponse,
)
from tamilocr_backend.config.constants import DatasetStatus
from tamilocr_backend.domain.entities.dataset import (
    AnnotationEntity,
    DatasetEntity,
    DatasetVersionEntity,
)
from tamilocr_backend.domain.repositories.dataset_repository import (
    AnnotationRepository,
    DatasetRepository,
    DatasetVersionRepository,
)
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.infrastructure.storage import StorageBackend
from tamilocr_backend.shared.exceptions import ConflictError, NotFoundError
from tamilocr_backend.shared.utils import generate_id

logger = get_logger(__name__)


class DatasetService:
    def __init__(
        self,
        dataset_repo: DatasetRepository,
        version_repo: DatasetVersionRepository,
        annotation_repo: AnnotationRepository | None = None,
        storage: StorageBackend | None = None,
    ) -> None:
        self._dataset_repo = dataset_repo
        self._version_repo = version_repo
        self._annotation_repo = annotation_repo
        self._storage = storage

    async def create_dataset(self, request: DatasetCreateRequest, owner_id: str | None) -> DatasetResponse:
        slug = request.name.lower().replace(' ', '-').replace('_', '-')
        existing = await self._dataset_repo.get_by_slug(slug)
        if existing:
            raise ConflictError(message=f'Dataset with slug "{slug}" already exists')

        now = datetime.now(UTC)
        dataset = DatasetEntity(
            id=generate_id(),
            name=request.name,
            slug=slug,
            description=request.description,
            version='0.1.0',
            status=DatasetStatus.DRAFT,
            category=request.category,
            license=request.license,
            language=request.language,
            document_types=[],
            total_samples=0,
            total_images=0,
            metadata={},
            tags=request.tags,
            is_public=request.is_public,
            owner_id=owner_id,
            created_at=now,
            updated_at=now,
        )
        created = await self._dataset_repo.create(dataset)
        logger.info('Dataset created', dataset_id=created.id, slug=slug)
        return self._to_response(created)

    async def get_dataset(self, dataset_id: str) -> DatasetResponse:
        dataset = await self._dataset_repo.get(dataset_id)
        if not dataset:
            raise NotFoundError(message='Dataset not found')
        return self._to_response(dataset)

    async def update_dataset(self, dataset_id: str, request: DatasetUpdateRequest) -> DatasetResponse:
        dataset = await self._dataset_repo.get(dataset_id)
        if not dataset:
            raise NotFoundError(message='Dataset not found')

        if request.name is not None:
            dataset.name = request.name
        if request.description is not None:
            dataset.description = request.description
        if request.category is not None:
            dataset.category = request.category
        if request.is_public is not None:
            dataset.is_public = request.is_public
        if request.tags is not None:
            dataset.tags = request.tags

        dataset.updated_at = datetime.now(UTC)
        updated = await self._dataset_repo.update(dataset)
        return self._to_response(updated)

    async def list_datasets(
        self, offset: int = 0, limit: int = 20, category: str | None = None, owner_id: str | None = None
    ) -> PaginatedDatasetResponse:
        filters: dict[str, Any] = {}
        if category:
            filters['category'] = category
        if owner_id:
            filters['owner_id'] = owner_id

        datasets, total = await self._dataset_repo.list(filters=filters, offset=offset, limit=limit)
        return PaginatedDatasetResponse(
            items=[self._to_response(d) for d in datasets],
            total=total,
            offset=offset,
            limit=limit,
        )

    async def import_annotation(
        self,
        dataset_id: str,
        image_data: bytes,
        image_filename: str,
        text: str,
        owner_id: str,
    ) -> AnnotationImportResponse:
        dataset = await self._dataset_repo.get(dataset_id)
        _ = owner_id  # reserved for ownership validation
        if not dataset:
            raise NotFoundError(message='Dataset not found')

        sample_id = generate_id()
        storage_path = f'datasets/{dataset_id}/{sample_id}/{image_filename}'

        if self._storage:
            image_path = await self._storage.store(storage_path, image_data)
        else:
            image_path = storage_path

        now = datetime.now(UTC)
        annotation = AnnotationEntity(
            sample_id=sample_id,
            dataset_id=dataset_id,
            dataset_version=dataset.version,
            image_path=image_path,
            text=text,
            bounding_box={},
            created_at=now,
            updated_at=now,
        )

        if self._annotation_repo:
            created = await self._annotation_repo.create(annotation)
        else:
            created = annotation

        dataset.total_samples += 1
        dataset.total_images += 1
        dataset.updated_at = now
        await self._dataset_repo.update(dataset)

        logger.info('Annotation imported', dataset_id=dataset_id, sample_id=sample_id)
        return AnnotationImportResponse(
            annotation_id=created.id,
            sample_id=sample_id,
            image_path=image_path,
            text=text,
            dataset_id=dataset_id,
        )

    async def create_version(self, dataset_id: str, request: DatasetVersionCreateRequest) -> DatasetVersionResponse:
        dataset = await self._dataset_repo.get(dataset_id)
        if not dataset:
            raise NotFoundError(message='Dataset not found')

        existing = await self._version_repo.get_by_dataset_and_version(dataset_id, request.version)
        if existing:
            raise ConflictError(message=f'Version "{request.version}" already exists')

        now = datetime.now(UTC)
        version = DatasetVersionEntity(
            dataset_id=dataset_id,
            version=request.version,
            previous_version=request.previous_version or dataset.version,
            change_log=request.change_log,
            total_samples=dataset.total_samples,
            created_at=now,
        )
        created = await self._version_repo.create(version)

        dataset.version = request.version
        dataset.updated_at = now
        await self._dataset_repo.update(dataset)

        logger.info('Dataset version created', dataset_id=dataset_id, version=request.version)
        return self._version_to_response(created)

    async def publish_version(self, dataset_id: str, version: str) -> DatasetVersionResponse:
        dataset = await self._dataset_repo.get(dataset_id)
        if not dataset:
            raise NotFoundError(message='Dataset not found')

        ver = await self._version_repo.get_by_dataset_and_version(dataset_id, version)
        if not ver:
            raise NotFoundError(message=f'Version "{version}" not found')
        if ver.is_published:
            raise ConflictError(message=f'Version "{version}" is already published')

        now = datetime.now(UTC)
        ver.is_published = True
        ver.published_at = now
        updated = await self._version_repo.update(ver)

        logger.info('Dataset version published', dataset_id=dataset_id, version=version)
        return self._version_to_response(updated)

    async def list_versions(self, dataset_id: str) -> list[DatasetVersionResponse]:
        dataset = await self._dataset_repo.get(dataset_id)
        if not dataset:
            raise NotFoundError(message='Dataset not found')
        versions = await self._version_repo.list_by_dataset(dataset_id)
        return [self._version_to_response(v) for v in versions]

    @staticmethod
    def _to_response(entity: DatasetEntity) -> DatasetResponse:
        return DatasetResponse(
            id=entity.id,
            name=entity.name,
            slug=entity.slug,
            description=entity.description,
            version=entity.version,
            status=entity.status.value if hasattr(entity.status, 'value') else entity.status,
            category=entity.category,
            license=entity.license,
            language=entity.language,
            total_samples=entity.total_samples,
            total_images=entity.total_images,
            is_public=entity.is_public,
            tags=entity.tags,
            owner_id=entity.owner_id,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )

    @staticmethod
    def _version_to_response(entity: DatasetVersionEntity) -> DatasetVersionResponse:
        return DatasetVersionResponse(
            id=entity.id,
            dataset_id=entity.dataset_id,
            version=entity.version,
            change_log=entity.change_log,
            total_samples=entity.total_samples,
            is_published=entity.is_published,
            published_at=entity.published_at,
            created_at=entity.created_at,
        )
