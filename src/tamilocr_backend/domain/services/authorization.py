# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from abc import ABC, abstractmethod

from tamilocr_backend.config.constants import OrganizationRole, Role
from tamilocr_backend.domain.entities.user import UserEntity
from tamilocr_backend.shared.exceptions import ForbiddenError


class AuthorizationService(ABC):
    @abstractmethod
    async def require_organization_role(
        self,
        org_id: str,
        user_id: str,
        min_role: OrganizationRole = OrganizationRole.MEMBER,
    ) -> None: ...

    @abstractmethod
    async def get_organization_role(
        self,
        org_id: str,
        user_id: str,
    ) -> OrganizationRole | None: ...


def require_ownership(resource_owner_id: str | None, current_user: UserEntity) -> None:
    if resource_owner_id is not None and current_user.id != resource_owner_id:
        raise ForbiddenError(message='You do not own this resource')


def require_admin(current_user: UserEntity) -> None:
    if current_user.role != Role.ADMIN:
        raise ForbiddenError(message='Admin privileges required')


def require_role(current_user: UserEntity, min_role: Role) -> None:
    role_hierarchy = {
        Role.ANONYMOUS: 0,
        Role.USER: 1,
        Role.CONTRIBUTOR: 2,
        Role.MAINTAINER: 3,
        Role.ADMIN: 4,
        Role.SERVICE: 5,
    }
    if role_hierarchy.get(current_user.role, 0) < role_hierarchy.get(min_role, 0):
        raise ForbiddenError(message=f'Requires role: {min_role.value}')
