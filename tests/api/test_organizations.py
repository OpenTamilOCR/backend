from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_organization(client: AsyncClient, auth_headers):
    payload = {'name': 'Test Organization', 'slug': 'test-org', 'description': 'A test org'}
    response = await client.post('/v1/organizations', json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data['name'] == 'Test Organization'
    assert data['slug'] == 'test-org'


@pytest.mark.asyncio
async def test_create_organization_duplicate_slug(client: AsyncClient, auth_headers):
    payload = {'name': 'My Org', 'slug': 'dup-org', 'description': ''}
    await client.post('/v1/organizations', json=payload, headers=auth_headers)
    response = await client.post('/v1/organizations', json=payload, headers=auth_headers)
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_create_organization_unauthenticated(client: AsyncClient):
    payload = {'name': 'Org', 'slug': 'org', 'description': ''}
    response = await client.post('/v1/organizations', json=payload)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_organizations(client: AsyncClient, auth_headers):
    response = await client.get('/v1/organizations', headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert 'items' in data


@pytest.mark.asyncio
async def test_get_organization(client: AsyncClient, auth_headers):
    create_resp = await client.post(
        '/v1/organizations', json={'name': 'Get Test', 'slug': 'get-test', 'description': ''}, headers=auth_headers
    )
    org_id = create_resp.json()['id']

    response = await client.get(f'/v1/organizations/{org_id}', headers=auth_headers)
    assert response.status_code == 200
    assert response.json()['slug'] == 'get-test'


@pytest.mark.asyncio
async def test_get_organization_not_found(client: AsyncClient, auth_headers):
    response = await client.get('/v1/organizations/nonexistent-id', headers=auth_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_organization(client: AsyncClient, auth_headers):
    create_resp = await client.post(
        '/v1/organizations',
        json={'name': 'Update Test', 'slug': 'update-test', 'description': ''},
        headers=auth_headers,
    )
    org_id = create_resp.json()['id']

    response = await client.put(f'/v1/organizations/{org_id}', json={'name': 'Updated Name'}, headers=auth_headers)
    assert response.status_code == 200
    assert response.json()['name'] == 'Updated Name'


@pytest.mark.asyncio
async def test_add_member(client: AsyncClient, auth_headers):
    create_resp = await client.post(
        '/v1/organizations',
        json={'name': 'Member Test', 'slug': 'member-test-2', 'description': ''},
        headers=auth_headers,
    )
    org_id = create_resp.json()['id']

    # Register a different user to add as member
    reg_payload = {'username': 'new_member_user', 'email': 'new_member_user@example.com', 'password': 'SecurePass123!'}
    reg_resp = await client.post('/v1/auth/register', json=reg_payload)
    assert reg_resp.status_code == 201

    # Get the new user's ID via /me
    other_token = reg_resp.json()['access_token']
    me_resp = await client.get('/v1/auth/me', headers={'Authorization': f'Bearer {other_token}'})
    assert me_resp.status_code == 200
    other_user_id = me_resp.json()['id']

    response = await client.post(
        f'/v1/organizations/{org_id}/members',
        json={'user_id': other_user_id, 'role': 'member'},
        headers=auth_headers,
    )
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_create_team(client: AsyncClient, auth_headers):
    create_resp = await client.post(
        '/v1/organizations', json={'name': 'Team Test', 'slug': 'team-test', 'description': ''}, headers=auth_headers
    )
    org_id = create_resp.json()['id']

    response = await client.post(
        f'/v1/organizations/{org_id}/teams',
        json={'name': 'Test Team', 'description': ''},
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.json()['name'] == 'Test Team'
