# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from abc import abstractmethod

from tamilocr_backend.domain.entities.model import ModelEntity, ModelVersionEntity
from tamilocr_backend.domain.repositories.base import Repository


class ModelRepository(Repository[ModelEntity]):
    @abstractmethod
    async def get_by_slug(self, slug: str) -> ModelEntity | None: ...


class ModelVersionRepository(Repository[ModelVersionEntity]):
    @abstractmethod
    async def get_by_model_and_version(self, model_id: str, version: str) -> ModelVersionEntity | None: ...

    @abstractmethod
    async def list_by_model(self, model_id: str) -> list[ModelVersionEntity]: ...
