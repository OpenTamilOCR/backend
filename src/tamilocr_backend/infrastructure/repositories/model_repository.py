# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from sqlalchemy import select

from tamilocr_backend.domain.entities.model import ModelEntity, ModelVersionEntity
from tamilocr_backend.domain.repositories.model_repository import (
    ModelRepository,
    ModelVersionRepository,
)
from tamilocr_backend.infrastructure.database.models.model import (
    ModelModel,
    ModelVersionModel,
)
from tamilocr_backend.infrastructure.repositories.base import SQLBaseRepository


class SQLModelRepository(SQLBaseRepository[ModelEntity, ModelModel], ModelRepository):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = ModelModel

    async def get_by_slug(self, slug: str) -> ModelEntity | None:
        result = await self.session.execute(select(ModelModel).where(ModelModel.slug == slug))
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    def _from_model(self, model: ModelModel) -> ModelEntity:
        return ModelEntity(
            id=model.id,
            name=model.name,
            slug=model.slug,
            description=model.description,
            engine=model.engine,
            engine_version=model.engine_version,
            status=model.status,
            current_version=model.current_version,
            license=model.license,
            language=model.language,
            metrics=model.metrics,
            metadata=model.extra_metadata,
            tags=model.tags,
            is_public=model.is_public,
            owner_id=model.owner_id,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class SQLModelVersionRepository(SQLBaseRepository[ModelVersionEntity, ModelVersionModel], ModelVersionRepository):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = ModelVersionModel

    async def get_by_model_and_version(self, model_id: str, version: str) -> ModelVersionEntity | None:
        result = await self.session.execute(
            select(ModelVersionModel).where(
                ModelVersionModel.model_id == model_id,
                ModelVersionModel.version == version,
            )
        )
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    async def list_by_model(self, model_id: str) -> list[ModelVersionEntity]:
        result = await self.session.execute(
            select(ModelVersionModel)
            .where(ModelVersionModel.model_id == model_id)
            .order_by(ModelVersionModel.created_at.desc())
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    def _from_model(self, model: ModelVersionModel) -> ModelVersionEntity:
        return ModelVersionEntity(
            id=model.id,
            model_id=model.model_id,
            version=model.version,
            previous_version=model.previous_version,
            change_log=model.change_log,
            training_dataset_id=model.training_dataset_id,
            training_dataset_version=model.training_dataset_version,
            training_experiment_id=model.training_experiment_id,
            training_config=model.training_config,
            metrics=model.metrics,
            file_checksums=model.file_checksums,
            file_sizes=model.file_sizes,
            is_published=model.is_published,
            published_at=model.published_at,
            created_at=model.created_at,
        )
