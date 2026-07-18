# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime

from tamilocr_backend.config.constants import OrganizationRole
from tamilocr_backend.domain.value_objects.base import BaseEntity


class OrganizationEntity(BaseEntity):
    name: str
    slug: str
    description: str = ''
    avatar_url: str | None = None
    is_verified: bool = False
    owner_id: str
    settings: dict = {}
    created_at: datetime
    updated_at: datetime


class TeamEntity(BaseEntity):
    name: str
    description: str = ''
    organization_id: str
    created_at: datetime
    updated_at: datetime


class MembershipEntity(BaseEntity):
    user_id: str
    organization_id: str
    team_id: str | None = None
    role: OrganizationRole = OrganizationRole.MEMBER
    created_at: datetime
