# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_datasets_empty(client: AsyncClient):
    response = await client.get('/v1/datasets')
    assert response.status_code == 200
    data = response.json()
    assert data['items'] == []
    assert data['total'] == 0
    assert data['offset'] == 0
    assert data['limit'] == 20


@pytest.mark.asyncio
async def test_create_dataset(client: AsyncClient, auth_headers):
    payload = {
        'name': 'Tamil Character Dataset',
        'description': 'A test dataset for Tamil OCR',
        'category': 'character_recognition',
        'license': 'CC-BY-4.0',
        'language': 'tam',
    }
    response = await client.post('/v1/datasets', json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data['name'] == 'Tamil Character Dataset'
    assert data['slug'] == 'tamil-character-dataset'
    assert data['category'] == 'character_recognition'
    assert data['status'] == 'draft'
    assert data['total_samples'] == 0
    assert data['total_images'] == 0
    assert data['is_public'] is True
    assert data['version'] == '0.1.0'
    assert 'id' in data


@pytest.mark.asyncio
async def test_create_dataset_unauthenticated(client: AsyncClient):
    payload = {
        'name': 'Unauthorized Dataset',
        'description': 'Should fail',
        'category': 'test',
    }
    response = await client.post('/v1/datasets', json=payload)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_dataset(client: AsyncClient, auth_headers):
    create_payload = {
        'name': 'Get Test Dataset',
        'description': 'Dataset for get test',
        'category': 'testing',
    }
    create_resp = await client.post('/v1/datasets', json=create_payload, headers=auth_headers)
    dataset_id = create_resp.json()['id']

    response = await client.get(f'/v1/datasets/{dataset_id}')
    assert response.status_code == 200
    data = response.json()
    assert data['name'] == 'Get Test Dataset'
    assert data['id'] == dataset_id


@pytest.mark.asyncio
async def test_get_dataset_not_found(client: AsyncClient):
    response = await client.get('/v1/datasets/nonexistent-id')
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_dataset(client: AsyncClient, auth_headers):
    create_payload = {
        'name': 'Update Test Dataset',
        'description': 'Before update',
        'category': 'testing',
    }
    create_resp = await client.post('/v1/datasets', json=create_payload, headers=auth_headers)
    dataset_id = create_resp.json()['id']

    update_payload = {
        'name': 'Updated Dataset Name',
        'description': 'After update',
    }
    response = await client.put(f'/v1/datasets/{dataset_id}', json=update_payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data['name'] == 'Updated Dataset Name'
    assert data['description'] == 'After update'


@pytest.mark.asyncio
async def test_list_datasets_with_pagination(client: AsyncClient, auth_headers):
    for i in range(3):
        payload = {
            'name': f'Paginated Dataset {i}',
            'description': f'Dataset number {i}',
            'category': 'pagination_test',
        }
        await client.post('/v1/datasets', json=payload, headers=auth_headers)

    response = await client.get('/v1/datasets?offset=0&limit=2')
    assert response.status_code == 200
    data = response.json()
    assert len(data['items']) == 2
    assert data['total'] >= 3
    assert data['offset'] == 0
    assert data['limit'] == 2


@pytest.mark.asyncio
async def test_list_dataset_versions(client: AsyncClient, auth_headers):
    create_payload = {
        'name': 'Version Test Dataset',
        'description': 'Dataset for version test',
        'category': 'testing',
    }
    create_resp = await client.post('/v1/datasets', json=create_payload, headers=auth_headers)
    dataset_id = create_resp.json()['id']

    response = await client.get(f'/v1/datasets/{dataset_id}/versions')
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    if data:
        assert data[0]['dataset_id'] == dataset_id
        assert data[0]['version'] == '0.1.0'
