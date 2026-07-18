# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_start_training(client: AsyncClient, auth_headers):
    response = await client.post(
        '/v1/training/runs?model_id=model-123&dataset_id=dataset-456',
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert 'experiment_id' in data
    assert 'job_id' in data
    assert data['status'] == 'pending'


@pytest.mark.asyncio
async def test_start_training_unauthenticated(client: AsyncClient):
    response = await client.post(
        '/v1/training/runs?model_id=model-123&dataset_id=dataset-456',
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_cancel_training(client: AsyncClient, auth_headers):
    create_resp = await client.post(
        '/v1/training/runs?model_id=model-abc&dataset_id=dataset-def',
        headers=auth_headers,
    )
    exp_id = create_resp.json()['experiment_id']

    response = await client.post(
        f'/v1/training/runs/{exp_id}/cancel',
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data['status'] == 'cancelled'
