# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import builtins
from abc import ABC, abstractmethod
from typing import Any, TypeVar

from tamilocr_backend.domain.value_objects.base import BaseEntity

T = TypeVar('T', bound=BaseEntity)


class Repository[T: BaseEntity](ABC):
    @abstractmethod
    async def create(self, entity: T) -> T: ...

    @abstractmethod
    async def get(self, id: str) -> T | None: ...

    @abstractmethod
    async def update(self, entity: T) -> T: ...

    @abstractmethod
    async def delete(self, id: str) -> None: ...

    @abstractmethod
    async def list(
        self,
        filters: dict[str, Any] | None = None,
        sort: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[builtins.list[T], int]: ...

    @abstractmethod
    async def count(self, filters: dict[str, Any] | None = None) -> int: ...
