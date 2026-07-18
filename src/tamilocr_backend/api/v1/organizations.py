# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from tamilocr_backend.api.dependencies import (
    get_current_user,
    get_organization_service,
)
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
from tamilocr_backend.application.organization.service import OrganizationService
from tamilocr_backend.domain.entities.user import UserEntity

router = APIRouter(prefix='/organizations', tags=['organizations'])


@router.post(
    '',
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
    description='Create a new organization.',
)
async def create_organization(
    request: OrganizationCreateRequest,
    _current_user: UserEntity = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service),
) -> OrganizationResponse:
    return await org_service.create_organization(request, owner_id=_current_user.id)


@router.get(
    '',
    response_model=PaginatedOrganizationResponse,
    description='List organizations.',
)
async def list_organizations(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    _current_user: UserEntity = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service),
) -> PaginatedOrganizationResponse:
    return await org_service.list_organizations(owner_id=_current_user.id, offset=offset, limit=limit)


@router.get(
    '/{org_id}',
    response_model=OrganizationResponse,
    description='Get organization details.',
)
async def get_organization(
    org_id: str,
    org_service: OrganizationService = Depends(get_organization_service),
) -> OrganizationResponse:
    return await org_service.get_organization(org_id)


@router.put(
    '/{org_id}',
    response_model=OrganizationResponse,
    description='Update organization.',
)
async def update_organization(
    org_id: str,
    request: OrganizationUpdateRequest,
    _current_user: UserEntity = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service),
) -> OrganizationResponse:
    return await org_service.update_organization(org_id, request)


@router.delete(
    '/{org_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    description='Delete organization.',
)
async def delete_organization(
    org_id: str,
    _current_user: UserEntity = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service),
) -> None:
    await org_service.delete_organization(org_id)


@router.post(
    '/{org_id}/teams',
    response_model=TeamResponse,
    status_code=status.HTTP_201_CREATED,
    description='Create a team within an organization.',
)
async def create_team(
    org_id: str,
    request: TeamCreateRequest,
    _current_user: UserEntity = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service),
) -> TeamResponse:
    return await org_service.create_team(org_id, request)


@router.get(
    '/{org_id}/teams',
    response_model=list[TeamResponse],
    description='List teams in an organization.',
)
async def list_teams(
    org_id: str,
    _current_user: UserEntity = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service),
) -> list[TeamResponse]:
    return await org_service.list_teams(org_id)


@router.post(
    '/{org_id}/members',
    response_model=MembershipResponse,
    status_code=status.HTTP_201_CREATED,
    description='Add a member to the organization.',
)
async def add_member(
    org_id: str,
    request: AddMemberRequest,
    _current_user: UserEntity = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service),
) -> MembershipResponse:
    return await org_service.add_member(org_id, request)


@router.get(
    '/{org_id}/members',
    response_model=list[MembershipResponse],
    description='List organization members.',
)
async def list_members(
    org_id: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    _current_user: UserEntity = Depends(get_current_user),
    org_service: OrganizationService = Depends(get_organization_service),
) -> list[MembershipResponse]:
    members, _ = await org_service.list_members(org_id, offset=offset, limit=limit)
    return members
