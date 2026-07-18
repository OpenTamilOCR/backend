# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_experiments_empty(client: AsyncClient):
    response = await client.get('/v1/experiments')
    assert response.status_code == 200
    data = response.json()
    assert data['items'] == []
    assert data['total'] == 0
    assert data['offset'] == 0
    assert data['limit'] == 20


@pytest.mark.asyncio
async def test_create_experiment(client: AsyncClient, auth_headers):
    payload = {
        'name': 'Test OCR Experiment',
        'description': 'Testing OCR accuracy on Tamil dataset',
        'experiment_type': 'ocr',
        'hypothesis': 'Fine-tuning improves accuracy',
        'tags': ['ocr', 'tamil', 'fine-tuning'],
    }
    response = await client.post('/v1/experiments', json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert data['name'] == 'Test OCR Experiment'
    assert data['experiment_type'] == 'ocr'
    assert data['status'] == 'proposed'
    assert data['tags'] == ['ocr', 'tamil', 'fine-tuning']
    assert 'id' in data


@pytest.mark.asyncio
async def test_create_experiment_unauthenticated(client: AsyncClient):
    payload = {
        'name': 'Unauthorized',
        'experiment_type': 'ocr',
    }
    response = await client.post('/v1/experiments', json=payload)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_experiment(client: AsyncClient, auth_headers):
    create_payload = {
        'name': 'Get Test',
        'experiment_type': 'benchmark',
    }
    create_resp = await client.post('/v1/experiments', json=create_payload, headers=auth_headers)
    exp_id = create_resp.json()['id']

    response = await client.get(f'/v1/experiments/{exp_id}')
    assert response.status_code == 200
    data = response.json()
    assert data['name'] == 'Get Test'
    assert data['id'] == exp_id


@pytest.mark.asyncio
async def test_get_experiment_not_found(client: AsyncClient):
    response = await client.get('/v1/experiments/nonexistent-id')
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_experiment(client: AsyncClient, auth_headers):
    create_payload = {
        'name': 'Update Test',
        'experiment_type': 'training',
    }
    create_resp = await client.post('/v1/experiments', json=create_payload, headers=auth_headers)
    exp_id = create_resp.json()['id']

    update_payload = {
        'status': 'running',
        'hyperparameters': {'learning_rate': 0.001, 'batch_size': 32},
    }
    response = await client.put(f'/v1/experiments/{exp_id}', json=update_payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data['status'] == 'running'
    assert data['hyperparameters'] == {'learning_rate': 0.001, 'batch_size': 32}


@pytest.mark.asyncio
async def test_update_experiment_not_owner(client: AsyncClient, auth_headers, admin_auth_headers):
    create_payload = {
        'name': 'Owned by user',
        'experiment_type': 'ocr',
    }
    create_resp = await client.post('/v1/experiments', json=create_payload, headers=auth_headers)
    exp_id = create_resp.json()['id']

    update_payload = {'name': 'Hacked name'}
    response = await client.put(f'/v1/experiments/{exp_id}', json=update_payload, headers=admin_auth_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_delete_experiment(client: AsyncClient, auth_headers):
    create_payload = {
        'name': 'Delete Me',
        'experiment_type': 'ocr',
    }
    create_resp = await client.post('/v1/experiments', json=create_payload, headers=auth_headers)
    exp_id = create_resp.json()['id']

    response = await client.delete(f'/v1/experiments/{exp_id}', headers=auth_headers)
    assert response.status_code == 204

    get_resp = await client.get(f'/v1/experiments/{exp_id}')
    assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_experiment_not_owner(client: AsyncClient, auth_headers, admin_auth_headers):
    create_payload = {
        'name': 'Not mine to delete',
        'experiment_type': 'ocr',
    }
    create_resp = await client.post('/v1/experiments', json=create_payload, headers=auth_headers)
    exp_id = create_resp.json()['id']

    response = await client.delete(f'/v1/experiments/{exp_id}', headers=admin_auth_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_filter_experiments_by_status(client: AsyncClient, auth_headers):
    for name, status_val in [('Running Exp', 'running'), ('Completed Exp', 'completed')]:
        create_resp = await client.post(
            '/v1/experiments',
            json={
                'name': name,
                'experiment_type': 'ocr',
            },
            headers=auth_headers,
        )
        exp_id = create_resp.json()['id']
        await client.put(f'/v1/experiments/{exp_id}', json={'status': status_val}, headers=auth_headers)

    response = await client.get('/v1/experiments?status=completed')
    data = response.json()
    assert len(data['items']) >= 1
    assert all(item['status'] == 'completed' for item in data['items'])
