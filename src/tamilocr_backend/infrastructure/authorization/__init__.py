# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from tamilocr_backend.config.constants import OrganizationRole
from tamilocr_backend.domain.repositories.organization_repository import MembershipRepository
from tamilocr_backend.domain.services.authorization import AuthorizationService
from tamilocr_backend.shared.exceptions import ForbiddenError


class SQLAuthorizationService(AuthorizationService):
    def __init__(self, membership_repo: MembershipRepository) -> None:
        self._membership_repo = membership_repo

    async def require_organization_role(
        self,
        org_id: str,
        user_id: str,
        min_role: OrganizationRole = OrganizationRole.MEMBER,
    ) -> None:
        role = await self.get_organization_role(org_id, user_id)
        if role is None:
            raise ForbiddenError(message='You are not a member of this organization')

        role_hierarchy = {
            OrganizationRole.VIEWER: 0,
            OrganizationRole.MEMBER: 1,
            OrganizationRole.ADMIN: 2,
            OrganizationRole.OWNER: 3,
        }
        if role_hierarchy.get(role, 0) < role_hierarchy.get(min_role, 0):
            raise ForbiddenError(
                message=f'Requires organization role: {min_role.value}'
            )

    async def get_organization_role(
        self,
        org_id: str,
        user_id: str,
    ) -> OrganizationRole | None:
        membership = await self._membership_repo.get_by_user_and_org(user_id, org_id)
        return membership.role if membership else None
