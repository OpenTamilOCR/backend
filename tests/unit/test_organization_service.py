from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from tamilocr_backend.application.organization.service import OrganizationService
from tamilocr_backend.domain.entities.organization import OrganizationEntity
from tamilocr_backend.shared.exceptions import ConflictError, NotFoundError


@pytest.fixture
def org_repo():
    return AsyncMock()


@pytest.fixture
def team_repo():
    return AsyncMock()


@pytest.fixture
def membership_repo():
    return AsyncMock()


@pytest.fixture
def org_service(org_repo, team_repo, membership_repo):
    return OrganizationService(org_repo=org_repo, team_repo=team_repo, membership_repo=membership_repo)


def _make_org(org_id: str = 'org-1', slug: str = 'test-org') -> OrganizationEntity:
    return OrganizationEntity(
        id=org_id,
        name='Test Organization',
        slug=slug,
        description='Description',
        owner_id='user-1',
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_create_organization(org_service, org_repo, membership_repo):
    org_repo.get_by_slug.return_value = None
    org_repo.create.return_value = _make_org()
    mock_membership = MagicMock()
    mock_membership.user_id = 'user-1'
    mock_membership.organization_id = 'org-1'
    mock_membership.team_id = None
    mock_membership.role = 'owner'
    mock_membership.created_at = datetime.now(UTC)
    membership_repo.create.return_value = mock_membership

    from tamilocr_backend.application.organization.schemas import OrganizationCreateRequest

    result = await org_service.create_organization(
        OrganizationCreateRequest(name='Test Org', slug='test-org'),
        owner_id='user-1',
    )
    assert result.name == 'Test Organization'
    assert result.slug == 'test-org'
    assert membership_repo.create.called


@pytest.mark.asyncio
async def test_create_organization_duplicate_slug(org_service, org_repo):
    org_repo.get_by_slug.return_value = _make_org()

    from tamilocr_backend.application.organization.schemas import OrganizationCreateRequest

    with pytest.raises(ConflictError, match='already exists'):
        await org_service.create_organization(
            OrganizationCreateRequest(name='Test Org', slug='test-org'),
            owner_id='user-1',
        )


@pytest.mark.asyncio
async def test_get_organization(org_service, org_repo):
    org_repo.get.return_value = _make_org()
    result = await org_service.get_organization('org-1')
    assert result.id == 'org-1'


@pytest.mark.asyncio
async def test_get_organization_not_found(org_service, org_repo):
    org_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        await org_service.get_organization('nonexistent')


@pytest.mark.asyncio
async def test_update_organization(org_service, org_repo):
    org = _make_org()
    org_repo.get.return_value = org
    org_repo.update.return_value = org

    from tamilocr_backend.application.organization.schemas import OrganizationUpdateRequest

    result = await org_service.update_organization('org-1', OrganizationUpdateRequest(name='Updated Org'))
    assert result.name == 'Updated Org'


@pytest.mark.asyncio
async def test_delete_organization(org_service, org_repo):
    org_repo.get.return_value = _make_org()
    await org_service.delete_organization('org-1')
    assert org_repo.delete.called


@pytest.mark.asyncio
async def test_delete_organization_not_found(org_service, org_repo):
    org_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        await org_service.delete_organization('nonexistent')


@pytest.mark.asyncio
async def test_list_organizations(org_service, org_repo):
    org_repo.list.return_value = ([_make_org()], 1)
    result = await org_service.list_organizations()
    assert result.total == 1


@pytest.mark.asyncio
async def test_list_organizations_by_owner(org_service, org_repo):
    org_repo.list_by_owner.return_value = ([_make_org()], 1)
    result = await org_service.list_organizations(owner_id='user-1')
    assert result.total == 1


@pytest.mark.asyncio
async def test_create_team(org_service, org_repo, team_repo):
    org_repo.get.return_value = _make_org()
    mock_team = MagicMock()
    mock_team.id = 'team-1'
    mock_team.name = 'Test Team'
    mock_team.description = ''
    mock_team.organization_id = 'org-1'
    mock_team.created_at = datetime.now(UTC)
    team_repo.create.return_value = mock_team

    from tamilocr_backend.application.organization.schemas import TeamCreateRequest

    result = await org_service.create_team('org-1', TeamCreateRequest(name='Test Team'))
    assert result.name == 'Test Team'


@pytest.mark.asyncio
async def test_create_team_org_not_found(org_service, org_repo):
    org_repo.get.return_value = None
    from tamilocr_backend.application.organization.schemas import TeamCreateRequest

    with pytest.raises(NotFoundError):
        await org_service.create_team('nonexistent', TeamCreateRequest(name='Team'))


@pytest.mark.asyncio
async def test_add_member(org_service, membership_repo):
    membership_repo.get_by_user_and_org.return_value = None
    mock_membership = MagicMock()
    mock_membership.user_id = 'user-2'
    mock_membership.organization_id = 'org-1'
    mock_membership.team_id = None
    mock_membership.role = 'member'
    mock_membership.created_at = datetime.now(UTC)
    membership_repo.create.return_value = mock_membership

    from tamilocr_backend.application.organization.schemas import AddMemberRequest

    result = await org_service.add_member('org-1', AddMemberRequest(user_id='user-2', role='member'))
    assert result.user_id == 'user-2'


@pytest.mark.asyncio
async def test_add_member_already_exists(org_service, membership_repo):
    membership_repo.get_by_user_and_org.return_value = MagicMock()
    from tamilocr_backend.application.organization.schemas import AddMemberRequest

    with pytest.raises(ConflictError, match='already a member'):
        await org_service.add_member('org-1', AddMemberRequest(user_id='user-2', role='member'))
