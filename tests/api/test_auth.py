# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient):
    payload = {
        'username': 'newuser',
        'email': 'newuser@example.com',
        'password': 'SecurePass123!',
        'display_name': 'New User',
    }
    response = await client.post('/v1/auth/register', json=payload)
    assert response.status_code == 201
    data = response.json()
    assert 'access_token' in data
    assert 'refresh_token' in data
    assert data['token_type'] == 'bearer'
    assert data['expires_in'] > 0


@pytest.mark.asyncio
async def test_register_duplicate_username(client: AsyncClient):
    payload = {
        'username': 'dup_user',
        'email': 'dup_first@example.com',
        'password': 'SecurePass123!',
    }
    await client.post('/v1/auth/register', json=payload)
    response = await client.post('/v1/auth/register', json=payload)
    assert response.status_code == 409
    data = response.json()
    assert 'errors' in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    payload1 = {
        'username': 'email_first',
        'email': 'shared@example.com',
        'password': 'SecurePass123!',
    }
    await client.post('/v1/auth/register', json=payload1)
    payload2 = {
        'username': 'email_second',
        'email': 'shared@example.com',
        'password': 'SecurePass123!',
    }
    response = await client.post('/v1/auth/register', json=payload2)
    assert response.status_code == 409
    assert 'errors' in response.json()


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, test_user):
    payload = {
        'username': test_user.username,
        'password': 'SecurePass123!',
    }
    response = await client.post('/v1/auth/login', json=payload)
    assert response.status_code == 200
    data = response.json()
    assert 'access_token' in data
    assert 'refresh_token' in data
    assert data['token_type'] == 'bearer'


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient, test_user):
    payload = {
        'username': test_user.username,
        'password': 'WrongPassword123!',
    }
    response = await client.post('/v1/auth/login', json=payload)
    assert response.status_code == 401
    assert 'errors' in response.json()


@pytest.mark.asyncio
async def test_login_nonexistent_user(client: AsyncClient):
    payload = {
        'username': 'nonexistent',
        'password': 'SomePass123!',
    }
    response = await client.post('/v1/auth/login', json=payload)
    assert response.status_code == 401
    assert 'errors' in response.json()


@pytest.mark.asyncio
async def test_refresh_success(client: AsyncClient, test_user, settings):
    from tamilocr_backend.security.jwt import create_refresh_token

    refresh = create_refresh_token(
        subject=test_user.id,
        role=test_user.role,
        settings=settings,
    )
    response = await client.post('/v1/auth/refresh', json={'refresh_token': refresh})
    assert response.status_code == 200
    data = response.json()
    assert 'access_token' in data
    assert 'refresh_token' in data


@pytest.mark.asyncio
async def test_refresh_invalid_token(client: AsyncClient):
    response = await client.post('/v1/auth/refresh', json={'refresh_token': 'invalid.token.here'})
    assert response.status_code == 401
    assert 'errors' in response.json()


@pytest.mark.asyncio
async def test_me_authenticated(client: AsyncClient, auth_headers):
    response = await client.get('/v1/auth/me', headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data['username'] == 'testuser'
    assert data['email'] == 'test@example.com'
    assert data['role'] == 'user'
    assert data['is_active'] is True


@pytest.mark.asyncio
async def test_me_unauthenticated(client: AsyncClient):
    response = await client.get('/v1/auth/me')
    assert response.status_code == 401
    assert 'errors' in response.json()


@pytest.mark.asyncio
async def test_me_invalid_token(client: AsyncClient):
    headers = {'Authorization': 'Bearer invalid.token.here'}
    response = await client.get('/v1/auth/me', headers=headers)
    assert response.status_code == 401
    assert 'errors' in response.json()
