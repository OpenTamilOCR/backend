# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_models_empty(client: AsyncClient):
    response = await client.get('/v1/models')
    assert response.status_code == 200
    data = response.json()
    assert data['items'] == []
    assert data['total'] == 0
    assert data['offset'] == 0
    assert data['limit'] == 20


@pytest.mark.asyncio
async def test_create_model(client: AsyncClient, auth_headers):
    payload = {
        'name': 'Tesseract Tamil Model',
        'description': 'A test model for Tamil OCR',
        'engine': 'tesseract',
        'engine_version': '5.3.3',
        'license': 'Apache-2.0',
        'language': 'tam',
    }
    response = await client.post('/v1/models', json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data['name'] == 'Tesseract Tamil Model'
    assert data['slug'] == 'tesseract-tamil-model'
    assert data['engine'] == 'tesseract'
    assert data['status'] == 'experimental'
    assert data['current_version'] == '0.1.0'
    assert data['is_public'] is True
    assert 'id' in data


@pytest.mark.asyncio
async def test_create_model_unauthenticated(client: AsyncClient):
    payload = {
        'name': 'Unauthorized Model',
        'description': 'Should fail',
        'engine': 'tesseract',
        'engine_version': '1.0',
    }
    response = await client.post('/v1/models', json=payload)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_model(client: AsyncClient, auth_headers):
    create_payload = {
        'name': 'Get Test Model',
        'description': 'Model for get test',
        'engine': 'tesseract',
        'engine_version': '5.0',
    }
    create_resp = await client.post('/v1/models', json=create_payload, headers=auth_headers)
    model_id = create_resp.json()['id']

    response = await client.get(f'/v1/models/{model_id}')
    assert response.status_code == 200
    data = response.json()
    assert data['name'] == 'Get Test Model'
    assert data['id'] == model_id


@pytest.mark.asyncio
async def test_get_model_not_found(client: AsyncClient):
    response = await client.get('/v1/models/nonexistent-id')
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_model(client: AsyncClient, auth_headers):
    create_payload = {
        'name': 'Update Test Model',
        'description': 'Before update',
        'engine': 'tesseract',
        'engine_version': '4.0',
    }
    create_resp = await client.post('/v1/models', json=create_payload, headers=auth_headers)
    model_id = create_resp.json()['id']

    update_payload = {
        'name': 'Updated Model Name',
        'description': 'After update',
    }
    response = await client.put(f'/v1/models/{model_id}', json=update_payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data['name'] == 'Updated Model Name'
    assert data['description'] == 'After update'


@pytest.mark.asyncio
async def test_list_models_with_pagination(client: AsyncClient, auth_headers):
    for i in range(3):
        payload = {
            'name': f'Paginated Model {i}',
            'description': f'Model number {i}',
            'engine': 'tesseract',
            'engine_version': '5.0',
        }
        await client.post('/v1/models', json=payload, headers=auth_headers)

    response = await client.get('/v1/models?offset=0&limit=2')
    assert response.status_code == 200
    data = response.json()
    assert len(data['items']) == 2
    assert data['total'] >= 3
    assert data['offset'] == 0
    assert data['limit'] == 2


@pytest.mark.asyncio
async def test_list_model_versions(client: AsyncClient, auth_headers):
    create_payload = {
        'name': 'Version Test Model',
        'description': 'Model for version test',
        'engine': 'tesseract',
        'engine_version': '5.0',
    }
    create_resp = await client.post('/v1/models', json=create_payload, headers=auth_headers)
    model_id = create_resp.json()['id']

    response = await client.get(f'/v1/models/{model_id}/versions')
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    if data:
        assert data[0]['model_id'] == model_id
        assert data[0]['version'] == '0.1.0'
