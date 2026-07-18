# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import builtins
from typing import Any, TypeVar

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from tamilocr_backend.domain.value_objects.base import BaseEntity
from tamilocr_backend.infrastructure.database.base import Base

TEntity = TypeVar('TEntity', bound=BaseEntity)
TModel = TypeVar('TModel', bound=Base)


class SQLBaseRepository[TEntity, TModel]:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.model_class: type[TModel] = None  # type: ignore[assignment]

    async def create(self, entity: TEntity) -> TEntity:
        model = self._to_model(entity)
        self.session.add(model)
        await self.session.flush()
        return self._from_model(model)

    async def get(self, id: str) -> TEntity | None:
        result = await self.session.execute(
            select(self.model_class).where(self.model_class.id == id)  # type: ignore[union-attr]
        )
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    async def update(self, entity: TEntity) -> TEntity:
        model = await self.session.get(self.model_class, entity.id)  # type: ignore[arg-type]
        if model is None:
            raise ValueError(f'{self.model_class.__name__} with id {entity.id} not found')
        for key, value in entity.to_dict().items():
            if hasattr(model, key):
                setattr(model, key, value)
        await self.session.flush()
        return self._from_model(model)

    async def delete(self, id: str) -> None:
        model = await self.session.get(self.model_class, id)  # type: ignore[arg-type]
        if model:
            await self.session.delete(model)
            await self.session.flush()

    async def list(
        self,
        filters: dict[str, Any] | None = None,
        sort: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[builtins.list[TEntity], int]:
        query = select(self.model_class)
        if filters:
            for key, value in filters.items():
                if hasattr(self.model_class, key):
                    query = query.where(
                        getattr(self.model_class, key) == value  # type: ignore[arg-type]
                    )
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0

        if sort:
            parts = sort.split(':')
            col = getattr(self.model_class, parts[0], None)
            if col is not None:
                query = query.order_by(col.desc() if len(parts) > 1 and parts[1] == 'desc' else col)
        query = query.offset(offset).limit(limit)
        result = await self.session.execute(query)
        models = result.scalars().all()
        return [self._from_model(m) for m in models], total

    async def count(self, filters: dict[str, Any] | None = None) -> int:
        query = select(func.count()).select_from(self.model_class)
        if filters:
            for key, value in filters.items():
                if hasattr(self.model_class, key):
                    query = query.where(getattr(self.model_class, key) == value)
        result = await self.session.execute(query)
        return result.scalar() or 0

    def _to_model(self, entity: TEntity) -> TModel:
        model_data = entity.to_dict()
        if 'extra_metadata' in model_data:
            model_data['metadata'] = model_data.pop('extra_metadata')
        return self.model_class(**model_data)

    def _from_model(self, model: TModel) -> TEntity:
        raise NotImplementedError
