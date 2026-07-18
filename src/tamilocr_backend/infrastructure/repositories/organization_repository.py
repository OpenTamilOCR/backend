# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from sqlalchemy import func, select

from tamilocr_backend.domain.entities.organization import (
    MembershipEntity,
    OrganizationEntity,
    TeamEntity,
)
from tamilocr_backend.domain.repositories.organization_repository import (
    MembershipRepository,
    OrganizationRepository,
    TeamRepository,
)
from tamilocr_backend.infrastructure.database.models.organization import (
    MembershipModel,
    OrganizationModel,
    TeamModel,
)
from tamilocr_backend.infrastructure.repositories.base import SQLBaseRepository


class SQLOrganizationRepository(SQLBaseRepository[OrganizationEntity, OrganizationModel], OrganizationRepository):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = OrganizationModel

    async def get_by_slug(self, slug: str) -> OrganizationEntity | None:
        result = await self.session.execute(select(OrganizationModel).where(OrganizationModel.slug == slug))
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    async def list_by_owner(
        self, owner_id: str, offset: int = 0, limit: int = 20
    ) -> tuple[list[OrganizationEntity], int]:
        query = (
            select(OrganizationModel)
            .where(OrganizationModel.owner_id == owner_id)
            .order_by(OrganizationModel.created_at.desc())
        )
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0
        result = await self.session.execute(query.offset(offset).limit(limit))
        models = result.scalars().all()
        return [self._from_model(m) for m in models], total

    def _from_model(self, model: OrganizationModel) -> OrganizationEntity:
        return OrganizationEntity(
            id=model.id,
            name=model.name,
            slug=model.slug,
            description=model.description,
            avatar_url=model.avatar_url,
            is_verified=model.is_verified,
            owner_id=model.owner_id,
            settings=model.settings,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class SQLTeamRepository(SQLBaseRepository[TeamEntity, TeamModel], TeamRepository):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = TeamModel

    async def list_by_organization(self, organization_id: str) -> list[TeamEntity]:
        result = await self.session.execute(
            select(TeamModel).where(TeamModel.organization_id == organization_id).order_by(TeamModel.created_at.desc())
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    def _from_model(self, model: TeamModel) -> TeamEntity:
        return TeamEntity(
            id=model.id,
            name=model.name,
            description=model.description,
            organization_id=model.organization_id,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )


class SQLMembershipRepository(SQLBaseRepository[MembershipEntity, MembershipModel], MembershipRepository):
    def __init__(self, session) -> None:
        super().__init__(session)
        self.model_class = MembershipModel

    async def get_by_user_and_org(self, user_id: str, organization_id: str) -> MembershipEntity | None:
        result = await self.session.execute(
            select(MembershipModel).where(
                MembershipModel.user_id == user_id,
                MembershipModel.organization_id == organization_id,
            )
        )
        model = result.scalar_one_or_none()
        return self._from_model(model) if model else None

    async def list_by_user(self, user_id: str) -> list[MembershipEntity]:
        result = await self.session.execute(
            select(MembershipModel)
            .where(MembershipModel.user_id == user_id)
            .order_by(MembershipModel.created_at.desc())
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    async def list_by_organization(
        self, organization_id: str, offset: int = 0, limit: int = 20
    ) -> tuple[list[MembershipEntity], int]:
        query = (
            select(MembershipModel)
            .where(MembershipModel.organization_id == organization_id)
            .order_by(MembershipModel.created_at.desc())
        )
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0
        result = await self.session.execute(query.offset(offset).limit(limit))
        models = result.scalars().all()
        return [self._from_model(m) for m in models], total

    async def list_by_team(self, team_id: str) -> list[MembershipEntity]:
        result = await self.session.execute(
            select(MembershipModel)
            .where(MembershipModel.team_id == team_id)
            .order_by(MembershipModel.created_at.desc())
        )
        models = result.scalars().all()
        return [self._from_model(m) for m in models]

    def _from_model(self, model: MembershipModel) -> MembershipEntity:
        return MembershipEntity(
            id=model.id,
            user_id=model.user_id,
            organization_id=model.organization_id,
            team_id=model.team_id,
            role=model.role,
            created_at=model.created_at,
        )
