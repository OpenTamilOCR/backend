# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from abc import abstractmethod

from tamilocr_backend.domain.entities.dataset import (
    AnnotationEntity,
    DatasetEntity,
    DatasetVersionEntity,
)
from tamilocr_backend.domain.repositories.base import Repository


class DatasetRepository(Repository[DatasetEntity]):
    @abstractmethod
    async def get_by_slug(self, slug: str) -> DatasetEntity | None: ...


class DatasetVersionRepository(Repository[DatasetVersionEntity]):
    @abstractmethod
    async def get_by_dataset_and_version(self, dataset_id: str, version: str) -> DatasetVersionEntity | None: ...

    @abstractmethod
    async def list_by_dataset(self, dataset_id: str) -> list[DatasetVersionEntity]: ...


class AnnotationRepository(Repository[AnnotationEntity]):
    @abstractmethod
    async def list_by_dataset(self, dataset_id: str) -> list[AnnotationEntity]: ...
