# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from abc import abstractmethod
from datetime import datetime
from typing import Any

from tamilocr_backend.domain.entities.analytics import AnalyticsEventEntity
from tamilocr_backend.domain.repositories.base import Repository


class AnalyticsEventRepository(Repository[AnalyticsEventEntity]):
    @abstractmethod
    async def count_by_type(self, event_type: str, since: datetime | None = None) -> int: ...

    @abstractmethod
    async def aggregate(self, event_type: str, group_by: str, since: datetime) -> list[dict[str, Any]]: ...

    @abstractmethod
    async def list_recent(self, limit: int = 100) -> list[AnalyticsEventEntity]: ...

    @abstractmethod
    async def delete_older_than(self, before: datetime) -> int: ...
