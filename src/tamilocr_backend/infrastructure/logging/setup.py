from __future__ import annotations

import logging
import sys

import structlog

from tamilocr_backend.config import Settings

SENSITIVE_FIELDS = {
    'secret_key',
    'password',
    'token',
    'secret',
    'authorization',
    'cookie',
    'access_token',
    'refresh_token',
    'jwt',
    'api_key',
    'credentials',
    'private_key',
    'session_id',
}


def _redact_sensitive_keys(_logger: object, _method_name: str, event_dict: dict) -> dict:
    for key in list(event_dict.keys()):
        key_lower = key.lower()
        if any(sensitive in key_lower for sensitive in SENSITIVE_FIELDS):
            event_dict[key] = '[REDACTED]'
    return event_dict


def _skip_health_check_logs(_logger: object, _method_name: str, event_dict: dict) -> dict:
    path = event_dict.get('path', '')
    if path.startswith(('/v1/health', '/v1/ready', '/v1/live', '/v1/metrics')):
        raise structlog.DropEvent
    return event_dict


def setup_logging(settings: Settings) -> None:
    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt='iso'),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        _redact_sensitive_keys,
        _skip_health_check_logs,
    ]

    if settings.is_development:
        processors.append(structlog.dev.ConsoleRenderer())
    else:
        processors.append(structlog.processors.JSONRenderer())

    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(log_level)
    root_logger.addHandler(handler)

    for lib in ('uvicorn', 'uvicorn.access', 'sqlalchemy.engine', 'celery.app.trace'):
        logging.getLogger(lib).setLevel(logging.WARNING)


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    return structlog.get_logger(name or __name__)
