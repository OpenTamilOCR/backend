# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_import_annotation(client: AsyncClient, auth_headers):
    create_resp = await client.post(
        '/v1/datasets',
        json={
            'name': 'Import Test Dataset',
            'description': 'Dataset for import test',
            'category': 'testing',
        },
        headers=auth_headers,
    )
    dataset_id = create_resp.json()['id']

    image_content = b'fake-png-data'
    response = await client.post(
        f'/v1/datasets/{dataset_id}/import',
        files={'image': ('test.png', image_content, 'image/png')},
        data={'text': 'Tamil test text'},
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data['dataset_id'] == dataset_id
    assert data['text'] == 'Tamil test text'
    assert 'annotation_id' in data
    assert 'sample_id' in data

    get_resp = await client.get(f'/v1/datasets/{dataset_id}')
    assert get_resp.json()['total_samples'] == 1
    assert get_resp.json()['total_images'] == 1


@pytest.mark.asyncio
async def test_import_annotation_unauthenticated(client: AsyncClient):
    response = await client.post(
        '/v1/datasets/nonexistent/import',
        files={'image': ('test.png', b'data', 'image/png')},
        data={'text': 'test'},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_import_annotation_dataset_not_found(client: AsyncClient, auth_headers):
    response = await client.post(
        '/v1/datasets/nonexistent-id/import',
        files={'image': ('test.png', b'data', 'image/png')},
        data={'text': 'test'},
        headers=auth_headers,
    )
    assert response.status_code == 404
