# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_admin_health(client: AsyncClient, admin_auth_headers):
    response = await client.get('/v1/admin/system/health', headers=admin_auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data['status'] == 'healthy'


@pytest.mark.asyncio
async def test_admin_health_unauthorized(client: AsyncClient, auth_headers):
    response = await client.get('/v1/admin/system/health', headers=auth_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_health_no_auth(client: AsyncClient):
    response = await client.get('/v1/admin/system/health')
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_admin_config(client: AsyncClient, admin_auth_headers):
    response = await client.get('/v1/admin/system/config', headers=admin_auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert 'app_name' in data
    assert 'app_version' in data
    assert 'environment' in data
    assert data['environment'] == 'testing'


@pytest.mark.asyncio
async def test_admin_config_unauthorized(client: AsyncClient, auth_headers):
    response = await client.get('/v1/admin/system/config', headers=auth_headers)
    assert response.status_code == 403
