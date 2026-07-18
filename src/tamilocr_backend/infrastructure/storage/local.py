# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import builtins
import os
from pathlib import Path

import aiofiles

from tamilocr_backend.infrastructure.storage.base import StorageBackend, StorageError


class LocalStorage(StorageBackend):
    def __init__(self, base_path: Path) -> None:
        self.base_path = base_path
        base_path.mkdir(parents=True, exist_ok=True)

    def _resolve_path(self, path: str) -> Path:
        resolved = (self.base_path / path).resolve()
        resolved_str = str(resolved)
        base_str = str(self.base_path.resolve())
        if not resolved_str.startswith(base_str):
            raise StorageError('Path traversal detected', path)
        resolved.parent.mkdir(parents=True, exist_ok=True)
        return resolved

    async def store(  # type: ignore[override]
        self, path: str, data: bytes, content_type: str = 'application/octet-stream'
    ) -> str:
        _ = content_type
        file_path = self._resolve_path(path)
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(data)
        return str(file_path)

    async def retrieve(self, path: str) -> bytes:
        file_path = self._resolve_path(path)
        if not file_path.exists():
            raise StorageError(f'File not found: {path}', path)
        async with aiofiles.open(file_path, 'rb') as f:
            return await f.read()

    async def delete(self, path: str) -> None:
        file_path = self._resolve_path(path)
        if file_path.exists():
            file_path.unlink()

    async def exists(self, path: str) -> bool:
        file_path = self._resolve_path(path)
        return file_path.exists()

    async def list(self, prefix: str) -> builtins.list[str]:
        dir_path = self._resolve_path(prefix)
        if not dir_path.exists():
            return []
        result = []
        for root, _, files in os.walk(dir_path):
            for f in files:
                full = Path(root) / f
                result.append(str(full.relative_to(self.base_path)))
        return result

    async def get_url(self, path: str, expires_in: int = 3600) -> str:
        _ = expires_in
        return str(self._resolve_path(path))

    async def delete_prefix(self, prefix: str) -> None:
        dir_path = self._resolve_path(prefix)
        if dir_path.exists():
            import shutil

            shutil.rmtree(dir_path)
