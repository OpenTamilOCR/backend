from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from tamilocr_backend.config.constants import Environment
from tamilocr_backend.main import create_app


@pytest.fixture
def app():
    settings = MagicMock()
    settings.app_name = 'Test'
    settings.app_version = '0.1.0'
    settings.is_development = False
    settings.api_cors_origins = ['*']
    settings.environment = Environment.TESTING
    settings.debug = False
    settings.rate_limit_enabled = False
    settings.otel_enabled = False
    settings.metrics_endpoint = '/v1/metrics'
    settings.api_max_upload_size_mb = 50
    settings.storage_backend = 'local'
    settings.storage_local_path = '/tmp/test'
    settings.search_backend = 'postgres'
    with (
        patch('tamilocr_backend.main.setup_logging'),
        patch('tamilocr_backend.main.setup_opentelemetry'),
        patch('tamilocr_backend.api.middleware.setup_middleware'),
        patch('tamilocr_backend.api.errors.setup_error_handlers'),
    ):
        application = create_app(settings)
        yield application


@pytest_asyncio.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url='http://test') as c:
        yield c


@pytest.mark.asyncio
async def test_liveness_endpoint(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url='http://test') as client:
        response = await client.get('/v1/live')
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'alive'
        assert 'uptime_seconds' in data
        assert isinstance(data['uptime_seconds'], float)


@pytest.mark.asyncio
async def test_health_endpoint_structure(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url='http://test') as client:
        response = await client.get('/v1/health')
        assert response.status_code == 200
        data = response.json()
        assert 'status' in data
        assert 'version' in data
        assert 'uptime_seconds' in data
        assert 'database' in data
        assert 'redis' in data
        assert 'storage' in data
        assert 'celery_worker' in data
        assert 'celery_beat' in data
        assert 'search' in data


@pytest.mark.asyncio
async def test_health_endpoint_no_sensitive_data(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url='http://test') as client:
        response = await client.get('/v1/health')
        assert response.status_code == 200
        body = response.text.lower()
        assert 'secret' not in body
        assert 'password' not in body
        assert 'key' not in body


@pytest.mark.asyncio
async def test_readiness_endpoint(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url='http://test') as client:
        response = await client.get('/v1/ready')
        assert response.status_code == 200
        data = response.json()
        assert 'status' in data
        assert 'checks' in data
        assert 'database' in data['checks']
        assert 'redis' in data['checks']
        assert 'storage' in data['checks']


@pytest.mark.asyncio
async def test_health_returns_version(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url='http://test') as client:
        response = await client.get('/v1/health')
        data = response.json()
        assert data['version'] == '0.1.0'


@pytest.mark.asyncio
async def test_health_reports_status(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url='http://test') as client:
        response = await client.get('/v1/health')
        data = response.json()
        assert data['status'] in ('healthy', 'degraded')


@pytest.mark.asyncio
async def test_metrics_endpoint_exists(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url='http://test') as client:
        response = await client.get('/v1/metrics')
        assert response.status_code == 200
        content = response.text
        assert 'python_info' in content


class TestHealthSchema:
    def test_health_schema_fields(self):
        from tamilocr_backend.api.schemas.common import HealthSchema

        schema = HealthSchema(
            status='healthy',
            version='0.1.0',
            uptime_seconds=123.45,
            database='ok',
            redis='ok',
            storage='ok',
            celery_worker='ok',
            celery_beat='ok',
            search='ok',
        )
        assert schema.status == 'healthy'
        assert schema.database == 'ok'
        assert schema.redis == 'ok'
        assert schema.storage == 'ok'
        assert schema.celery_worker == 'ok'
        assert schema.celery_beat == 'ok'
        assert schema.search == 'ok'

    def test_health_schema_defaults(self):
        from tamilocr_backend.api.schemas.common import HealthSchema

        schema = HealthSchema()
        assert schema.status == 'healthy'
        assert schema.database == 'unknown'
        assert schema.redis == 'unknown'
        assert schema.storage == 'unknown'
        assert schema.celery_worker == 'unknown'
        assert schema.celery_beat == 'unknown'
        assert schema.search == 'unknown'
