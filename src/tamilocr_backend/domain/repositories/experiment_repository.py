# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from abc import abstractmethod

from tamilocr_backend.domain.entities.experiment import ExperimentEntity
from tamilocr_backend.domain.repositories.base import Repository


class ExperimentRepository(Repository[ExperimentEntity]):
    @abstractmethod
    async def list_by_owner(
        self, owner_id: str, offset: int = 0, limit: int = 20
    ) -> tuple[list[ExperimentEntity], int]: ...

    @abstractmethod
    async def list_by_status(
        self, status: str, offset: int = 0, limit: int = 20
    ) -> tuple[list[ExperimentEntity], int]: ...
