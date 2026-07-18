# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select

from tamilocr_backend.domain.entities.audit import AuditEntryEntity
from tamilocr_backend.domain.repositories.audit_repository import AuditEntryRepository
from tamilocr_backend.infrastructure.database.models.audit import AuditEntryModel
from tamilocr_backend.infrastructure.repositories.base import SQLBaseRepository


class SQLAuditEntryRepository(SQLBaseRepository[AuditEntryEntity, AuditEntryModel], AuditEntryRepository):
    model_class = AuditEntryModel

    def __init__(self, session) -> None:
        super().__init__(session)

    def _from_model(self, model: AuditEntryModel) -> AuditEntryEntity:
        return AuditEntryEntity(
            id=model.id,
            event_type=model.event_type,
            aggregate_type=model.aggregate_type,
            aggregate_id=model.aggregate_id,
            actor_id=model.actor_id,
            action=model.action,
            changes=model.changes,
            ip_address=model.ip_address,
            user_agent=model.user_agent,
            created_at=model.created_at,
        )

    async def list_by_aggregate(
        self, aggregate_type: str, aggregate_id: str, offset: int = 0, limit: int = 20
    ) -> tuple[list[AuditEntryEntity], int]:
        from sqlalchemy import func

        count_q = select(func.count()).where(
            AuditEntryModel.aggregate_type == aggregate_type,
            AuditEntryModel.aggregate_id == aggregate_id,
        )
        total = (await self.session.execute(count_q)).scalar() or 0

        q = (
            select(AuditEntryModel)
            .where(
                AuditEntryModel.aggregate_type == aggregate_type,
                AuditEntryModel.aggregate_id == aggregate_id,
            )
            .order_by(AuditEntryModel.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        rows = (await self.session.execute(q)).scalars().all()
        return [self._from_model(m) for m in rows], total

    async def list_by_actor(
        self, actor_id: str, offset: int = 0, limit: int = 20
    ) -> tuple[list[AuditEntryEntity], int]:
        from sqlalchemy import func

        count_q = select(func.count()).where(AuditEntryModel.actor_id == actor_id)
        total = (await self.session.execute(count_q)).scalar() or 0

        q = (
            select(AuditEntryModel)
            .where(AuditEntryModel.actor_id == actor_id)
            .order_by(AuditEntryModel.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        rows = (await self.session.execute(q)).scalars().all()
        return [self._from_model(m) for m in rows], total

    async def delete_older_than(self, before: datetime) -> int:
        from sqlalchemy import delete

        result = await self.session.execute(
            delete(AuditEntryModel).where(AuditEntryModel.created_at < before)
        )
        await self.session.commit()
        return result.rowcount
