from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tamilocr_backend.config.constants import Environment


@pytest.fixture
def prod_settings():
    return MagicMock(
        app_name='Test',
        app_version='0.0.0',
        api_cors_origins=['http://localhost'],
        is_development=False,
        environment=Environment.PRODUCTION,
        debug=False,
        rate_limit_enabled=False,
        otel_enabled=False,
        metrics_endpoint='/v1/metrics',
        api_max_upload_size_mb=50,
    )


class TestAppCreation:
    def _create_app(self, settings=None):
        from tamilocr_backend.main import create_app

        if settings is None:
            settings = MagicMock()
            settings.app_name = 'Test'
            settings.app_version = '0.1.0'
            settings.is_development = True
            settings.api_cors_origins = ['*']
            settings.rate_limit_enabled = False
            settings.otel_enabled = False
            settings.metrics_endpoint = '/v1/metrics'
            settings.api_max_upload_size_mb = 50
        with (
            patch('tamilocr_backend.main.setup_logging'),
            patch('tamilocr_backend.main.setup_opentelemetry'),
            patch('tamilocr_backend.api.middleware.setup_middleware'),
            patch('tamilocr_backend.api.errors.setup_error_handlers'),
            patch('tamilocr_backend.main.setup_metrics'),
        ):
            return create_app(settings)

    def test_app_creates_successfully(self):
        app = self._create_app()
        assert app.title == 'Test'
        assert app.version == '0.1.0'

    def test_docs_enabled_in_development(self):
        settings = MagicMock()
        settings.app_name = 'Test'
        settings.app_version = '0.1.0'
        settings.is_development = True
        settings.api_cors_origins = ['*']
        settings.rate_limit_enabled = False
        settings.otel_enabled = False
        settings.metrics_endpoint = '/v1/metrics'
        settings.api_max_upload_size_mb = 50
        app = self._create_app(settings)
        assert app.docs_url == '/docs'
        assert app.redoc_url == '/redoc'
        assert app.openapi_url == '/openapi.json'

    def test_docs_disabled_in_production(self, prod_settings):
        app = self._create_app(prod_settings)
        assert app.docs_url is None
        assert app.redoc_url is None
        assert app.openapi_url is None


class TestStartup:
    def _create_app(self):
        from tamilocr_backend.main import create_app

        settings = MagicMock()
        settings.app_name = 'Test'
        settings.app_version = '0.1.0'
        settings.is_development = True
        settings.api_cors_origins = ['*']
        settings.rate_limit_enabled = False
        settings.otel_enabled = False
        settings.metrics_endpoint = '/v1/metrics'
        settings.api_max_upload_size_mb = 50
        with (
            patch('tamilocr_backend.main.setup_logging'),
            patch('tamilocr_backend.main.setup_opentelemetry'),
            patch('tamilocr_backend.api.middleware.setup_middleware'),
            patch('tamilocr_backend.api.errors.setup_error_handlers'),
            patch('tamilocr_backend.main.setup_metrics'),
        ):
            return create_app(settings)

    async def _trigger_startup(self, app):
        for handler in app.router.on_startup:
            result = handler()
            if hasattr(result, '__await__'):
                await result

    async def _trigger_shutdown(self, app):
        for handler in app.router.on_shutdown:
            result = handler()
            if hasattr(result, '__await__'):
                await result

    async def test_startup_initializes_database(self):
        app = self._create_app()
        with (
            patch('tamilocr_backend.infrastructure.database.session.init_database', AsyncMock()) as mock_db,
            patch('tamilocr_backend.infrastructure.cache.redis.init_redis', AsyncMock()),
            patch('tamilocr_backend.api.analytics_buffer.analytics_buffer.start'),
            patch('tamilocr_backend.infrastructure.event_bus.get_default_bus'),
            patch('tamilocr_backend.infrastructure.search.create_search_backend'),
            patch('tamilocr_backend.infrastructure.subscribers.search_indexer.register_search_subscribers'),
            patch('tamilocr_backend.infrastructure.subscribers.audit_logger.register_audit_subscribers'),
        ):
            await self._trigger_startup(app)
            mock_db.assert_awaited_once()

    async def test_startup_initializes_redis(self):
        app = self._create_app()
        with (
            patch('tamilocr_backend.infrastructure.database.session.init_database', AsyncMock()),
            patch('tamilocr_backend.infrastructure.cache.redis.init_redis', AsyncMock()) as mock_redis,
            patch('tamilocr_backend.api.analytics_buffer.analytics_buffer.start'),
            patch('tamilocr_backend.infrastructure.event_bus.get_default_bus'),
            patch('tamilocr_backend.infrastructure.search.create_search_backend'),
            patch('tamilocr_backend.infrastructure.subscribers.search_indexer.register_search_subscribers'),
            patch('tamilocr_backend.infrastructure.subscribers.audit_logger.register_audit_subscribers'),
        ):
            await self._trigger_startup(app)
            mock_redis.assert_awaited_once()

    async def test_startup_starts_analytics_buffer(self):
        app = self._create_app()
        with (
            patch('tamilocr_backend.infrastructure.database.session.init_database', AsyncMock()),
            patch('tamilocr_backend.infrastructure.cache.redis.init_redis', AsyncMock()),
            patch('tamilocr_backend.api.analytics_buffer.analytics_buffer.start') as mock_start,
            patch('tamilocr_backend.infrastructure.event_bus.get_default_bus'),
            patch('tamilocr_backend.infrastructure.search.create_search_backend'),
            patch('tamilocr_backend.infrastructure.subscribers.search_indexer.register_search_subscribers'),
            patch('tamilocr_backend.infrastructure.subscribers.audit_logger.register_audit_subscribers'),
        ):
            await self._trigger_startup(app)
            mock_start.assert_called_once()

    async def test_shutdown_stops_analytics_buffer(self):
        app = self._create_app()
        with (
            patch('tamilocr_backend.api.analytics_buffer.analytics_buffer.stop', AsyncMock()) as mock_stop,
            patch('tamilocr_backend.infrastructure.database.session.close_database', AsyncMock()),
            patch('tamilocr_backend.infrastructure.cache.redis.close_redis', AsyncMock()),
        ):
            await self._trigger_shutdown(app)
            mock_stop.assert_awaited_once()

    async def test_shutdown_closes_database(self):
        app = self._create_app()
        with (
            patch('tamilocr_backend.api.analytics_buffer.analytics_buffer.stop', AsyncMock()),
            patch('tamilocr_backend.infrastructure.database.session.close_database', AsyncMock()) as mock_db,
            patch('tamilocr_backend.infrastructure.cache.redis.close_redis', AsyncMock()),
        ):
            await self._trigger_shutdown(app)
            mock_db.assert_awaited_once()

    async def test_shutdown_closes_redis(self):
        app = self._create_app()
        with (
            patch('tamilocr_backend.api.analytics_buffer.analytics_buffer.stop', AsyncMock()),
            patch('tamilocr_backend.infrastructure.database.session.close_database', AsyncMock()),
            patch('tamilocr_backend.infrastructure.cache.redis.close_redis', AsyncMock()) as mock_redis,
        ):
            await self._trigger_shutdown(app)
            mock_redis.assert_awaited_once()
