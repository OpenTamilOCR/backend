# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from abc import abstractmethod

from tamilocr_backend.domain.entities.organization import (
    MembershipEntity,
    OrganizationEntity,
    TeamEntity,
)
from tamilocr_backend.domain.repositories.base import Repository


class OrganizationRepository(Repository[OrganizationEntity]):
    @abstractmethod
    async def get_by_slug(self, slug: str) -> OrganizationEntity | None: ...

    @abstractmethod
    async def list_by_owner(
        self, owner_id: str, offset: int = 0, limit: int = 20
    ) -> tuple[list[OrganizationEntity], int]: ...


class TeamRepository(Repository[TeamEntity]):
    @abstractmethod
    async def list_by_organization(self, organization_id: str) -> list[TeamEntity]: ...


class MembershipRepository(Repository[MembershipEntity]):
    @abstractmethod
    async def get_by_user_and_org(self, user_id: str, organization_id: str) -> MembershipEntity | None: ...

    @abstractmethod
    async def list_by_user(self, user_id: str) -> list[MembershipEntity]: ...

    @abstractmethod
    async def list_by_organization(
        self, organization_id: str, offset: int = 0, limit: int = 20
    ) -> tuple[list[MembershipEntity], int]: ...

    @abstractmethod
    async def list_by_team(self, team_id: str) -> list[MembershipEntity]: ...
