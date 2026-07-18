# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import builtins
from abc import ABC, abstractmethod


class StorageError(Exception):
    def __init__(self, message: str, path: str, original_error: Exception | None = None) -> None:
        self.path = path
        self.original_error = original_error
        super().__init__(message)


class StorageBackend(ABC):
    @abstractmethod
    async def store(self, path: str, data: bytes, content_type: str = 'application/octet-stream') -> str: ...

    @abstractmethod
    async def retrieve(self, path: str) -> bytes: ...

    @abstractmethod
    async def delete(self, path: str) -> None: ...

    @abstractmethod
    async def exists(self, path: str) -> bool: ...

    @abstractmethod
    async def list(self, prefix: str) -> builtins.list[str]: ...

    @abstractmethod
    async def get_url(self, path: str, expires_in: int = 3600) -> str: ...

    @abstractmethod
    async def delete_prefix(self, prefix: str) -> None: ...
