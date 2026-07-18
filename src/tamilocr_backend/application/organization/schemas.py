# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class OrganizationCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=256)
    slug: str = Field(..., min_length=1, max_length=128)
    description: str = ''


class OrganizationUpdateRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=256)
    description: str | None = None


class OrganizationResponse(BaseModel):
    id: str
    name: str
    slug: str
    description: str
    is_verified: bool
    owner_id: str
    created_at: datetime
    updated_at: datetime


class TeamCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    description: str = ''


class TeamResponse(BaseModel):
    id: str
    name: str
    description: str
    organization_id: str
    created_at: datetime


class MembershipResponse(BaseModel):
    user_id: str
    organization_id: str
    team_id: str | None = None
    role: str
    created_at: datetime


class AddMemberRequest(BaseModel):
    user_id: str = Field(..., description='User ID to add')
    role: str = 'member'
    team_id: str | None = None


class PaginatedOrganizationResponse(BaseModel):
    items: list[OrganizationResponse]
    total: int
    offset: int
    limit: int
