# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from abc import abstractmethod

from tamilocr_backend.domain.entities.benchmark import BenchmarkResultEntity, BenchmarkRunEntity
from tamilocr_backend.domain.repositories.base import Repository


class BenchmarkRunRepository(Repository[BenchmarkRunEntity]):
    @abstractmethod
    async def get_by_model_and_dataset(self, model_id: str, dataset_id: str) -> list[BenchmarkRunEntity]: ...


class BenchmarkResultRepository(Repository[BenchmarkResultEntity]):
    @abstractmethod
    async def get_by_model(self, model_id: str, limit: int = 20) -> list[BenchmarkResultEntity]: ...

    @abstractmethod
    async def get_leaderboard(
        self, dataset_id: str, metric: str = 'cer', limit: int = 20
    ) -> list[BenchmarkResultEntity]: ...
