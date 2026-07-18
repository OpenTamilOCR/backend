# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime

from tamilocr_backend.application.organization.schemas import (
    AddMemberRequest,
    MembershipResponse,
    OrganizationCreateRequest,
    OrganizationResponse,
    OrganizationUpdateRequest,
    PaginatedOrganizationResponse,
    TeamCreateRequest,
    TeamResponse,
)
from tamilocr_backend.config.constants import OrganizationRole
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
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.shared.exceptions import ConflictError, NotFoundError
from tamilocr_backend.shared.utils import generate_id

logger = get_logger(__name__)


class OrganizationService:
    def __init__(
        self,
        org_repo: OrganizationRepository,
        team_repo: TeamRepository,
        membership_repo: MembershipRepository,
    ) -> None:
        self._org_repo = org_repo
        self._team_repo = team_repo
        self._membership_repo = membership_repo

    async def create_organization(self, request: OrganizationCreateRequest, owner_id: str) -> OrganizationResponse:
        existing = await self._org_repo.get_by_slug(request.slug)
        if existing:
            raise ConflictError(message=f'Organization with slug "{request.slug}" already exists')

        now = datetime.now(UTC)
        org = OrganizationEntity(
            id=generate_id(),
            name=request.name,
            slug=request.slug,
            description=request.description,
            owner_id=owner_id,
            created_at=now,
            updated_at=now,
        )
        created = await self._org_repo.create(org)

        await self._membership_repo.create(
            MembershipEntity(
                user_id=owner_id,
                organization_id=created.id,
                role=OrganizationRole.OWNER,
                created_at=now,
            )
        )

        logger.info('Organization created', org_id=created.id, slug=request.slug)
        return self._to_response(created)

    async def get_organization(self, org_id: str) -> OrganizationResponse:
        org = await self._org_repo.get(org_id)
        if not org:
            raise NotFoundError(message='Organization not found')
        return self._to_response(org)

    async def update_organization(self, org_id: str, request: OrganizationUpdateRequest) -> OrganizationResponse:
        org = await self._org_repo.get(org_id)
        if not org:
            raise NotFoundError(message='Organization not found')
        if request.name is not None:
            org.name = request.name
        if request.description is not None:
            org.description = request.description
        org.updated_at = datetime.now(UTC)
        updated = await self._org_repo.update(org)
        return self._to_response(updated)

    async def list_organizations(
        self, owner_id: str | None = None, offset: int = 0, limit: int = 20
    ) -> PaginatedOrganizationResponse:
        if owner_id:
            orgs, total = await self._org_repo.list_by_owner(owner_id, offset=offset, limit=limit)
        else:
            orgs, total = await self._org_repo.list(offset=offset, limit=limit)
        return PaginatedOrganizationResponse(
            items=[self._to_response(o) for o in orgs],
            total=total,
            offset=offset,
            limit=limit,
        )

    async def delete_organization(self, org_id: str) -> None:
        org = await self._org_repo.get(org_id)
        if not org:
            raise NotFoundError(message='Organization not found')
        await self._org_repo.delete(org_id)

    async def create_team(self, org_id: str, request: TeamCreateRequest) -> TeamResponse:
        org = await self._org_repo.get(org_id)
        if not org:
            raise NotFoundError(message='Organization not found')
        now = datetime.now(UTC)
        team = TeamEntity(
            id=generate_id(),
            name=request.name,
            description=request.description,
            organization_id=org_id,
            created_at=now,
            updated_at=now,
        )
        created = await self._team_repo.create(team)
        return TeamResponse(
            id=created.id,
            name=created.name,
            description=created.description,
            organization_id=created.organization_id,
            created_at=created.created_at,
        )

    async def list_teams(self, org_id: str) -> list[TeamResponse]:
        teams = await self._team_repo.list_by_organization(org_id)
        return [
            TeamResponse(
                id=t.id,
                name=t.name,
                description=t.description,
                organization_id=t.organization_id,
                created_at=t.created_at,
            )
            for t in teams
        ]

    async def add_member(self, org_id: str, request: AddMemberRequest) -> MembershipResponse:
        existing = await self._membership_repo.get_by_user_and_org(request.user_id, org_id)
        if existing:
            raise ConflictError(message='User is already a member')

        now = datetime.now(UTC)
        membership = MembershipEntity(
            user_id=request.user_id,
            organization_id=org_id,
            team_id=request.team_id,
            role=OrganizationRole(request.role),
            created_at=now,
        )
        created = await self._membership_repo.create(membership)
        return MembershipResponse(
            user_id=created.user_id,
            organization_id=created.organization_id,
            team_id=created.team_id,
            role=created.role.value if hasattr(created.role, 'value') else created.role,
            created_at=created.created_at,
        )

    async def list_members(self, org_id: str, offset: int = 0, limit: int = 20) -> tuple[list[MembershipResponse], int]:
        members, total = await self._membership_repo.list_by_organization(org_id, offset=offset, limit=limit)
        return [
            MembershipResponse(
                user_id=m.user_id,
                organization_id=m.organization_id,
                team_id=m.team_id,
                role=m.role.value if hasattr(m.role, 'value') else m.role,
                created_at=m.created_at,
            )
            for m in members
        ], total

    @staticmethod
    def _to_response(entity: OrganizationEntity) -> OrganizationResponse:
        return OrganizationResponse(
            id=entity.id,
            name=entity.name,
            slug=entity.slug,
            description=entity.description,
            is_verified=entity.is_verified,
            owner_id=entity.owner_id,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
