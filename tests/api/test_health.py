# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_health_check(client):
    response = await client.get('/v1/health')
    assert response.status_code == 200
    data = response.json()
    assert data['status'] == 'healthy'
    assert 'version' in data
    assert 'uptime_seconds' in data


@pytest.mark.asyncio
async def test_readiness_check(client):
    response = await client.get('/v1/ready')
    assert response.status_code == 200
    assert response.json()['status'] == 'ready'


@pytest.mark.asyncio
async def test_liveness_check(client):
    response = await client.get('/v1/live')
    assert response.status_code == 200
    assert response.json()['status'] == 'alive'
