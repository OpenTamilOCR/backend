# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_jobs_empty(client: AsyncClient, auth_headers):
    response = await client.get('/v1/jobs', headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data['items'] == []
    assert data['total'] == 0


@pytest.mark.asyncio
async def test_list_jobs_unauthorized(client: AsyncClient):
    response = await client.get('/v1/jobs')
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_job_not_found(client: AsyncClient, auth_headers):
    response = await client.get('/v1/jobs/nonexistent-job-id', headers=auth_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_jobs_with_pagination(client: AsyncClient, auth_headers):
    response = await client.get('/v1/jobs?offset=0&limit=5', headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data['offset'] == 0
    assert data['limit'] == 5
