# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_my_profile(client: AsyncClient, auth_headers):
    response = await client.get('/v1/users/me', headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data['username'] == 'testuser'
    assert data['email'] == 'test@example.com'
    assert data['role'] == 'user'


@pytest.mark.asyncio
async def test_get_my_profile_unauthorized(client: AsyncClient):
    response = await client.get('/v1/users/me')
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_update_profile(client: AsyncClient, auth_headers):
    payload = {'display_name': 'Updated Name'}
    response = await client.put('/v1/users/me', json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data['display_name'] == 'Updated Name'


@pytest.mark.asyncio
async def test_change_password(client: AsyncClient, auth_headers, test_user):
    _ = test_user  # fixture used for user setup
    payload = {
        'current_password': 'SecurePass123!',
        'new_password': 'NewSecurePass456!',
    }
    response = await client.post('/v1/users/me/password', json=payload, headers=auth_headers)
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_change_password_wrong_current(client: AsyncClient, auth_headers):
    payload = {
        'current_password': 'WrongPassword123!',
        'new_password': 'NewSecurePass456!',
    }
    response = await client.post('/v1/users/me/password', json=payload, headers=auth_headers)
    assert response.status_code == 400
    assert 'errors' in response.json()


@pytest.mark.asyncio
async def test_admin_list_users(client: AsyncClient, admin_auth_headers):
    response = await client.get('/v1/users', headers=admin_auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert 'items' in data
    assert 'total' in data
    assert data['total'] >= 0


@pytest.mark.asyncio
async def test_non_admin_cannot_list_users(client: AsyncClient, auth_headers):
    response = await client.get('/v1/users', headers=auth_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_get_user_by_id(client: AsyncClient, admin_auth_headers, test_user):
    response = await client.get(f'/v1/users/{test_user.id}', headers=admin_auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data['username'] == 'testuser'


@pytest.mark.asyncio
async def test_admin_deactivate_user(client: AsyncClient, admin_auth_headers, test_user):
    response = await client.post(f'/v1/users/{test_user.id}/deactivate', headers=admin_auth_headers)
    assert response.status_code == 204
