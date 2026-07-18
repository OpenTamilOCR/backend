# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from sqlalchemy import select

from tamilocr_backend.domain.entities.user import UserEntity
from tamilocr_backend.domain.repositories.user_repository import UserRepository
from tamilocr_backend.infrastructure.database.models.user import UserModel
from tamilocr_backend.infrastructure.repositories.base import SQLBaseRepository


class SQLUserRepository(SQLBaseRepository[UserEntity, UserModel], UserRepository):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = UserModel

    async def get_by_username(self, username: str) -> UserEntity | None:
        result = await self.session.execute(select(UserModel).where(UserModel.username == username))
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    async def get_by_email(self, email: str) -> UserEntity | None:
        result = await self.session.execute(select(UserModel).where(UserModel.email == email))
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    async def get_by_api_key_hash(self, api_key_hash: str) -> UserEntity | None:
        result = await self.session.execute(select(UserModel).where(UserModel.api_key_hash == api_key_hash))
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    def _from_model(self, model: UserModel) -> UserEntity:
        return UserEntity(
            id=model.id,
            username=model.username,
            email=model.email,
            hashed_password=model.hashed_password,
            role=model.role,
            is_active=model.is_active,
            is_verified=model.is_verified,
            display_name=model.display_name,
            api_key_hash=model.api_key_hash,
            last_login_at=model.last_login_at,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
