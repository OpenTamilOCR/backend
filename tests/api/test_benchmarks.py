# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_benchmark_results_empty(client: AsyncClient):
    response = await client.get('/v1/benchmarks/results')
    assert response.status_code == 200
    data = response.json()
    assert data['items'] == []
    assert data['total'] == 0


@pytest.mark.asyncio
async def test_get_benchmark_run_not_found(client: AsyncClient):
    response = await client.get('/v1/benchmarks/runs/nonexistent-run')
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_leaderboard_missing_dataset_id(client: AsyncClient):
    response = await client.get('/v1/benchmarks/leaderboard')
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_leaderboard_with_dataset(client: AsyncClient):
    response = await client.get('/v1/benchmarks/leaderboard?dataset_id=some-dataset')
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_list_results_with_model_filter(client: AsyncClient):
    response = await client.get('/v1/benchmarks/results?model_id=nonexistent-model')
    assert response.status_code == 200
    data = response.json()
    assert data['items'] == []


@pytest.mark.asyncio
async def test_list_results_pagination(client: AsyncClient):
    response = await client.get('/v1/benchmarks/results?offset=0&limit=10')
    assert response.status_code == 200
    data = response.json()
    assert data['offset'] == 0
    assert data['limit'] == 10
