from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_invalid_jwt_token(client: AsyncClient):
    headers = {'Authorization': 'Bearer invalid.jwt.token'}
    response = await client.get('/v1/auth/me', headers=headers)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_access_token_not_accepted_for_refresh(client: AsyncClient, settings, test_user):
    from tamilocr_backend.security.jwt import create_access_token

    token = create_access_token(subject=test_user.id, role=test_user.role, settings=settings)

    response = await client.post('/v1/auth/refresh', json={'refresh_token': token})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_payload_too_large(client: AsyncClient, auth_headers):
    large_data = 'x' * (60 * 1024 * 1024)
    response = await client.post(
        '/v1/datasets',
        json={'name': 'large', 'description': large_data, 'category': 'ocr', 'language': 'tam'},
        headers=auth_headers,
    )
    assert response.status_code == 413


@pytest.mark.asyncio
async def test_invalid_route(client: AsyncClient):
    response = await client.get('/v1/nonexistent-route')
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_method_not_allowed(client: AsyncClient):
    response = await client.put('/v1/auth/login')
    assert response.status_code == 405


@pytest.mark.asyncio
async def test_xss_in_payload(client: AsyncClient):
    payload = {
        'username': '<script>alert("xss")</script>',
        'email': 'xss@test.com',
        'password': 'SecurePass123!',
    }
    response = await client.post('/v1/auth/register', json=payload)
    assert response.status_code in (201, 422)


@pytest.mark.asyncio
async def test_duplicate_dataset_creation(client: AsyncClient, auth_headers):
    payload = {'name': 'dup-dataset', 'description': '', 'category': 'ocr', 'language': 'tam'}
    await client.post('/v1/datasets', json=payload, headers=auth_headers)
    response = await client.post('/v1/datasets', json=payload, headers=auth_headers)
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_admin_route_by_non_admin(client: AsyncClient, auth_headers):
    response = await client.get('/v1/admin/system/config', headers=auth_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_nonexistent_dataset_detail(client: AsyncClient, auth_headers):
    response = await client.get('/v1/datasets/nonexistent-id', headers=auth_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_nonexistent_job_detail(client: AsyncClient, auth_headers):
    response = await client.get('/v1/jobs/nonexistent-id', headers=auth_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_nonexistent_model_detail(client: AsyncClient, auth_headers):
    response = await client.get('/v1/models/nonexistent-id', headers=auth_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_unauthenticated_access_to_public_route(client: AsyncClient):
    response = await client.get('/v1/health')
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_empty_pagination(client: AsyncClient):
    response = await client.get('/v1/datasets?offset=0&limit=20')
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_negative_limit(client: AsyncClient):
    response = await client.get('/v1/datasets?limit=-1')
    assert response.status_code == 422
