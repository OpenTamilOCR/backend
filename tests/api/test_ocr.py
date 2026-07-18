# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_recognize_invalid_image(client: AsyncClient):
    payload = {
        'image_base64': 'dGVzdA==',
        'engine': 'tesseract',
        'language': 'tam',
    }
    response = await client.post('/v1/ocr/recognize', json=payload)
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_ocr_job(client: AsyncClient, auth_headers):
    import base64

    valid_b64 = base64.b64encode(b'fake-image-bytes').decode()
    payload = {
        'image_base64': valid_b64,
        'engine': 'tesseract',
        'language': 'tam',
    }
    response = await client.post('/v1/ocr/jobs', json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert 'job_id' in data
    assert data['status'] == 'pending'


@pytest.mark.asyncio
async def test_create_ocr_job_unauthorized(client: AsyncClient):
    payload = {
        'image_base64': 'dGVzdA==',
        'engine': 'tesseract',
    }
    response = await client.post('/v1/ocr/jobs', json=payload)
    assert response.status_code == 401
