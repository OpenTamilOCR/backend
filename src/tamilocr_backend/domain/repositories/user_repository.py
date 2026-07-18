# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from abc import abstractmethod

from tamilocr_backend.domain.entities.user import UserEntity
from tamilocr_backend.domain.repositories.base import Repository


class UserRepository(Repository[UserEntity]):
    @abstractmethod
    async def get_by_username(self, username: str) -> UserEntity | None: ...

    @abstractmethod
    async def get_by_email(self, email: str) -> UserEntity | None: ...

    @abstractmethod
    async def get_by_api_key_hash(self, api_key_hash: str) -> UserEntity | None: ...
