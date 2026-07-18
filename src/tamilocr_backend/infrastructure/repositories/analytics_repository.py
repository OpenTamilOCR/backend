# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import func, select, text

from tamilocr_backend.domain.entities.analytics import AnalyticsEventEntity
from tamilocr_backend.domain.repositories.analytics_repository import AnalyticsEventRepository
from tamilocr_backend.infrastructure.database.models.analytics import AnalyticsEventModel
from tamilocr_backend.infrastructure.repositories.base import SQLBaseRepository


class SQLAnalyticsEventRepository(
    SQLBaseRepository[AnalyticsEventEntity, AnalyticsEventModel], AnalyticsEventRepository
):
    model_class = AnalyticsEventModel

    def __init__(self, session) -> None:
        super().__init__(session)

    async def count_by_type(self, event_type: str, since: datetime | None = None) -> int:
        query = select(func.count()).where(AnalyticsEventModel.event_type == event_type)
        if since:
            query = query.where(AnalyticsEventModel.created_at >= since)
        result = await self.session.execute(query)
        return result.scalar() or 0

    async def aggregate(self, event_type: str, group_by: str, since: datetime) -> list[dict[str, Any]]:
        allowed_columns = {'event_type', 'user_id', 'path', 'method', 'status_code', 'ip_address'}
        if group_by not in allowed_columns:
            raise ValueError(f'Invalid group_by: {group_by}. Must be one of {allowed_columns}')

        stmt = text(
            f"""
            SELECT {group_by} as key, COUNT(*) as count, MAX(created_at) as last_event
            FROM analytics_events
            WHERE event_type = :event_type AND created_at >= :since
            GROUP BY {group_by}
            ORDER BY count DESC
            """
        )
        result = await self.session.execute(stmt, {'event_type': event_type, 'since': since})
        rows = result.fetchall()
        return [{'key': row.key, 'count': row.count, 'last_event': row.last_event} for row in rows]

    async def list_recent(self, limit: int = 100) -> list[AnalyticsEventEntity]:
        result = await self.session.execute(
            select(AnalyticsEventModel).order_by(AnalyticsEventModel.created_at.desc()).limit(limit)
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    async def delete_older_than(self, before: datetime) -> int:
        result = await self.session.execute(select(AnalyticsEventModel).where(AnalyticsEventModel.created_at < before))
        models = result.scalars().all()
        count = len(models)
        for model in models:
            await self.session.delete(model)
        await self.session.flush()
        return count

    def _from_model(self, model: AnalyticsEventModel) -> AnalyticsEventEntity:
        return AnalyticsEventEntity(
            id=model.id,
            event_type=model.event_type,
            user_id=model.user_id,
            session_id=model.session_id,
            ip_address=model.ip_address,
            user_agent=model.user_agent,
            path=model.path,
            method=model.method,
            status_code=model.status_code,
            duration_ms=model.duration_ms,
            properties=model.properties,
            created_at=model.created_at,
        )
