# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_security_headers_present(client: AsyncClient):
    response = await client.get('/v1/health')
    assert response.headers.get('X-Content-Type-Options') == 'nosniff'
    assert response.headers.get('X-Frame-Options') == 'DENY'
    assert response.headers.get('X-XSS-Protection') == '0'
    assert response.headers.get('Referrer-Policy') == 'strict-origin-when-cross-origin'


@pytest.mark.asyncio
async def test_security_headers_on_error(client: AsyncClient):
    response = await client.get('/v1/auth/me')
    assert response.status_code == 401
    assert response.headers.get('X-Content-Type-Options') == 'nosniff'
    assert response.headers.get('X-Frame-Options') == 'DENY'


@pytest.mark.asyncio
async def test_request_id_header(client: AsyncClient):
    response = await client.get('/v1/health')
    assert 'X-Request-ID' in response.headers
    assert len(response.headers['X-Request-ID']) > 0


@pytest.mark.asyncio
async def test_rate_limit_remaining_header(client: AsyncClient, auth_headers):
    response = await client.get('/v1/users/me', headers=auth_headers)
    assert 'X-RateLimit-Remaining' in response.headers


@pytest.mark.asyncio
async def test_payload_too_large(client: AsyncClient):
    response = await client.post(
        '/v1/auth/register',
        content=b'x' * (60 * 1024 * 1024),
        headers={'Content-Type': 'application/json'},
    )
    assert response.status_code == 413
