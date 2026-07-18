# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from abc import abstractmethod
from datetime import datetime

from tamilocr_backend.domain.entities.audit import AuditEntryEntity
from tamilocr_backend.domain.repositories.base import Repository


class AuditEntryRepository(Repository[AuditEntryEntity]):
    @abstractmethod
    async def list_by_aggregate(
        self, aggregate_type: str, aggregate_id: str, offset: int = 0, limit: int = 20
    ) -> tuple[list[AuditEntryEntity], int]: ...

    @abstractmethod
    async def list_by_actor(
        self, actor_id: str, offset: int = 0, limit: int = 20
    ) -> tuple[list[AuditEntryEntity], int]: ...

    @abstractmethod
    async def delete_older_than(self, before: datetime) -> int: ...
