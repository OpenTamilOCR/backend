from __future__ import annotations

import json
import logging
from io import StringIO

import pytest
import structlog


@pytest.fixture
def json_logger():
    """Create a logger that outputs JSON."""
    stream = StringIO()

    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt='iso'),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=False,
    )

    handler = logging.StreamHandler(stream)
    handler.setLevel(logging.DEBUG)
    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    for h in root.handlers[:]:
        root.removeHandler(h)
    root.addHandler(handler)

    logger = structlog.get_logger('test')
    return logger, stream


class TestLoggingFormat:
    def test_json_output(self, json_logger):
        logger, stream = json_logger
        logger.info('test message', key='value')
        output = stream.getvalue()
        parsed = json.loads(output)
        assert parsed['event'] == 'test message'
        assert parsed['key'] == 'value'
        assert parsed['level'] == 'info'
        assert 'timestamp' in parsed

    def test_log_levels(self, json_logger):
        logger, stream = json_logger
        logger.info('info msg')
        logger.warning('warn msg')
        logger.error('error msg')
        output = stream.getvalue()
        lines = [json.loads(line) for line in output.strip().split('\n') if line]
        levels = [line['level'] for line in lines]
        assert 'info' in levels
        assert 'warning' in levels
        assert 'error' in levels

    def test_error_includes_traceback(self, json_logger):
        logger, stream = json_logger
        try:
            raise RuntimeError('test error')
        except RuntimeError:
            logger.exception('error occurred')
        output = stream.getvalue()
        assert 'RuntimeError' in output
        assert 'test error' in output

    def test_extra_context(self, json_logger):
        logger, stream = json_logger
        logger.info('request', method='GET', path='/test', status_code=200)
        output = stream.getvalue()
        parsed = json.loads(output)
        assert parsed['method'] == 'GET'
        assert parsed['path'] == '/test'
        assert parsed['status_code'] == 200


class TestLoggingRedaction:
    def test_secret_key_redacted(self):
        from tamilocr_backend.infrastructure.logging.setup import _redact_sensitive_keys

        result = _redact_sensitive_keys(None, '', {'secret_key': 'my-secret', 'normal': 'value'})
        assert result['secret_key'] == '[REDACTED]'
        assert result['normal'] == 'value'

    def test_password_redacted(self):
        from tamilocr_backend.infrastructure.logging.setup import _redact_sensitive_keys

        result = _redact_sensitive_keys(None, '', {'password': 'hunter2', 'user': 'admin'})
        assert result['password'] == '[REDACTED]'

    def test_token_redacted(self):
        from tamilocr_backend.infrastructure.logging.setup import _redact_sensitive_keys

        result = _redact_sensitive_keys(None, '', {'access_token': 'abc123', 'refresh_token': 'def456'})
        assert result['access_token'] == '[REDACTED]'
        assert result['refresh_token'] == '[REDACTED]'

    def test_case_insensitive_redaction(self):
        from tamilocr_backend.infrastructure.logging.setup import _redact_sensitive_keys

        result = _redact_sensitive_keys(None, '', {'SECRET_KEY': 'super-secret', 'Secret': 'value'})
        assert result['SECRET_KEY'] == '[REDACTED]'
        assert result['Secret'] == '[REDACTED]'

    def test_skip_health_check_logs(self):
        from tamilocr_backend.infrastructure.logging.setup import _skip_health_check_logs

        with pytest.raises(structlog.DropEvent):
            _skip_health_check_logs(None, '', {'path': '/v1/health'})

        with pytest.raises(structlog.DropEvent):
            _skip_health_check_logs(None, '', {'path': '/v1/metrics'})

        result = _skip_health_check_logs(None, '', {'path': '/v1/ocr'})
        assert result['path'] == '/v1/ocr'

    def test_normal_path_not_dropped(self):
        from tamilocr_backend.infrastructure.logging.setup import _skip_health_check_logs

        result = _skip_health_check_logs(None, '', {'path': '/v1/auth/login', 'method': 'POST'})
        assert result is not None


class TestLoggingSetup:
    def test_setup_logging_development(self):
        from unittest.mock import MagicMock

        from tamilocr_backend.config.constants import Environment
        from tamilocr_backend.infrastructure.logging.setup import setup_logging

        settings = MagicMock()
        settings.log_level = 'DEBUG'
        settings.is_development = True
        settings.environment = Environment.DEVELOPMENT

        setup_logging(settings)
        logger = structlog.get_logger('test')
        assert logger is not None
