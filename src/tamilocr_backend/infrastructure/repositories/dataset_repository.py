# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from sqlalchemy import select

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
from tamilocr_backend.infrastructure.database.models.dataset import (
    AnnotationModel,
    DatasetModel,
    DatasetVersionModel,
)
from tamilocr_backend.infrastructure.repositories.base import SQLBaseRepository


class SQLDatasetRepository(SQLBaseRepository[DatasetEntity, DatasetModel], DatasetRepository):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = DatasetModel

    async def get_by_slug(self, slug: str) -> DatasetEntity | None:
        result = await self.session.execute(select(DatasetModel).where(DatasetModel.slug == slug))
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    def _from_model(self, model: DatasetModel) -> DatasetEntity:
        return DatasetEntity(
            id=model.id,
            name=model.name,
            slug=model.slug,
            description=model.description,
            version=model.version,
            status=model.status,
            category=model.category,
            license=model.license,
            language=model.language,
            script=model.script,
            document_types=model.document_types,
            annotation_level=model.annotation_level,
            annotation_format=model.annotation_format,
            total_samples=model.total_samples,
            total_images=model.total_images,
            statistics=model.statistics,
            metadata=model.extra_metadata,
            tags=model.tags,
            is_public=model.is_public,
            owner_id=model.owner_id,
            parent_version=model.parent_version,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class SQLDatasetVersionRepository(
    SQLBaseRepository[DatasetVersionEntity, DatasetVersionModel], DatasetVersionRepository
):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = DatasetVersionModel

    async def get_by_dataset_and_version(self, dataset_id: str, version: str) -> DatasetVersionEntity | None:
        result = await self.session.execute(
            select(DatasetVersionModel).where(
                DatasetVersionModel.dataset_id == dataset_id,
                DatasetVersionModel.version == version,
            )
        )
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    async def list_by_dataset(self, dataset_id: str) -> list[DatasetVersionEntity]:
        result = await self.session.execute(
            select(DatasetVersionModel)
            .where(DatasetVersionModel.dataset_id == dataset_id)
            .order_by(DatasetVersionModel.created_at.desc())
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    def _from_model(self, model: DatasetVersionModel) -> DatasetVersionEntity:
        return DatasetVersionEntity(
            id=model.id,
            dataset_id=model.dataset_id,
            version=model.version,
            previous_version=model.previous_version,
            change_log=model.change_log,
            total_samples=model.total_samples,
            checksums=model.checksums,
            manifest=model.manifest,
            is_published=model.is_published,
            published_at=model.published_at,
            created_at=model.created_at,
        )


class SQLAnnotationRepository(SQLBaseRepository[AnnotationEntity, AnnotationModel], AnnotationRepository):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = AnnotationModel

    async def list_by_dataset(self, dataset_id: str) -> list[AnnotationEntity]:
        from sqlalchemy import select

        result = await self.session.execute(
            select(AnnotationModel).where(AnnotationModel.dataset_id == dataset_id)
        )
        return [self._from_model(m) for m in result.scalars().all()]

    def _from_model(self, model: AnnotationModel) -> AnnotationEntity:
        return AnnotationEntity(
            id=model.id,
            sample_id=model.sample_id,
            dataset_id=model.dataset_id,
            dataset_version=model.dataset_version,
            image_path=model.image_path,
            text=model.text,
            language=model.language,
            script=model.script,
            level=model.level,
            bounding_box=model.bounding_box,
            ground_truth_tier=model.ground_truth_tier,
            verified=model.verified,
            metadata=model.extra_metadata,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
