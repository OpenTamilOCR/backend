# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from tamilocr_backend.application.model.schemas import (
    ModelCreateRequest,
    ModelResponse,
    ModelUpdateRequest,
    ModelVersionCreateRequest,
    ModelVersionResponse,
    PaginatedModelResponse,
)
from tamilocr_backend.config.constants import ModelStatus
from tamilocr_backend.domain.entities.model import ModelEntity, ModelVersionEntity
from tamilocr_backend.domain.repositories.model_repository import (
    ModelRepository,
    ModelVersionRepository,
)
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.shared.exceptions import ConflictError, NotFoundError
from tamilocr_backend.shared.utils import generate_id

logger = get_logger(__name__)


class ModelService:
    def __init__(
        self,
        model_repo: ModelRepository,
        version_repo: ModelVersionRepository,
    ) -> None:
        self._model_repo = model_repo
        self._version_repo = version_repo

    async def create_model(self, request: ModelCreateRequest, owner_id: str | None) -> ModelResponse:
        slug = request.name.lower().replace(' ', '-').replace('_', '-')
        existing = await self._model_repo.get_by_slug(slug)
        if existing:
            raise ConflictError(message=f'Model with slug "{slug}" already exists')

        now = datetime.now(UTC)
        model = ModelEntity(
            id=generate_id(),
            name=request.name,
            slug=slug,
            description=request.description,
            engine=request.engine,
            engine_version=request.engine_version,
            status=ModelStatus.EXPERIMENTAL,
            current_version='0.1.0',
            license=request.license,
            language=request.language,
            tags=request.tags,
            is_public=request.is_public,
            owner_id=owner_id,
            created_at=now,
            updated_at=now,
        )
        created = await self._model_repo.create(model)
        logger.info('Model created', model_id=created.id, slug=slug)
        return self._to_response(created)

    async def get_model(self, model_id: str) -> ModelResponse:
        model = await self._model_repo.get(model_id)
        if not model:
            raise NotFoundError(message='Model not found')
        return self._to_response(model)

    async def update_model(self, model_id: str, request: ModelUpdateRequest) -> ModelResponse:
        model = await self._model_repo.get(model_id)
        if not model:
            raise NotFoundError(message='Model not found')

        if request.name is not None:
            model.name = request.name
        if request.description is not None:
            model.description = request.description
        if request.is_public is not None:
            model.is_public = request.is_public
        if request.tags is not None:
            model.tags = request.tags

        model.updated_at = datetime.now(UTC)
        updated = await self._model_repo.update(model)
        return self._to_response(updated)

    async def list_models(self, offset: int = 0, limit: int = 20, engine: str | None = None) -> PaginatedModelResponse:
        filters: dict[str, Any] = {}
        if engine:
            filters['engine'] = engine

        models, total = await self._model_repo.list(filters=filters, offset=offset, limit=limit)
        return PaginatedModelResponse(
            items=[self._to_response(m) for m in models],
            total=total,
            offset=offset,
            limit=limit,
        )

    async def create_version(self, model_id: str, request: ModelVersionCreateRequest) -> ModelVersionResponse:
        model = await self._model_repo.get(model_id)
        if not model:
            raise NotFoundError(message='Model not found')

        existing = await self._version_repo.get_by_model_and_version(model_id, request.version)
        if existing:
            raise ConflictError(message=f'Version "{request.version}" already exists')

        now = datetime.now(UTC)
        version = ModelVersionEntity(
            model_id=model_id,
            version=request.version,
            previous_version=request.previous_version or model.current_version,
            change_log=request.change_log,
            created_at=now,
        )
        created = await self._version_repo.create(version)

        model.current_version = request.version
        model.updated_at = now
        await self._model_repo.update(model)

        logger.info('Model version created', model_id=model_id, version=request.version)
        return self._version_to_response(created)

    async def publish_version(self, model_id: str, version: str) -> ModelVersionResponse:
        model = await self._model_repo.get(model_id)
        if not model:
            raise NotFoundError(message='Model not found')

        ver = await self._version_repo.get_by_model_and_version(model_id, version)
        if not ver:
            raise NotFoundError(message=f'Version "{version}" not found')
        if ver.is_published:
            raise ConflictError(message=f'Version "{version}" is already published')

        now = datetime.now(UTC)
        ver.is_published = True
        ver.published_at = now
        updated = await self._version_repo.update(ver)

        logger.info('Model version published', model_id=model_id, version=version)
        return self._version_to_response(updated)

    async def list_versions(self, model_id: str) -> list[ModelVersionResponse]:
        model = await self._model_repo.get(model_id)
        if not model:
            raise NotFoundError(message='Model not found')
        versions = await self._version_repo.list_by_model(model_id)
        return [self._version_to_response(v) for v in versions]

    @staticmethod
    def _to_response(entity: ModelEntity) -> ModelResponse:
        return ModelResponse(
            id=entity.id,
            name=entity.name,
            slug=entity.slug,
            description=entity.description,
            engine=entity.engine.value if hasattr(entity.engine, 'value') else entity.engine,
            engine_version=entity.engine_version,
            status=entity.status.value if hasattr(entity.status, 'value') else entity.status,
            current_version=entity.current_version,
            license=entity.license,
            language=entity.language,
            is_public=entity.is_public,
            tags=entity.tags,
            owner_id=entity.owner_id,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )

    @staticmethod
    def _version_to_response(entity: ModelVersionEntity) -> ModelVersionResponse:
        return ModelVersionResponse(
            id=entity.id,
            model_id=entity.model_id,
            version=entity.version,
            change_log=entity.change_log,
            is_published=entity.is_published,
            published_at=entity.published_at,
            created_at=entity.created_at,
        )
