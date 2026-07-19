# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

import structlog
from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from tamilocr_backend.api.v1.health import http_request_duration_seconds, http_requests_total
from tamilocr_backend.config import Settings, get_settings
from tamilocr_backend.config.constants import AnalyticsEventType
from tamilocr_backend.domain.entities.analytics import AnalyticsEventEntity
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.security.rate_limit import RateLimiter, RedisRateLimiter
from tamilocr_backend.shared.utils import generate_id

logger = get_logger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        request_id = request.headers.get('X-Request-ID', generate_id())
        structlog.contextvars.bind_contextvars(request_id=request_id)
        response = await call_next(request)
        response.headers['X-Request-ID'] = request_id
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        start = time.monotonic()
        response = await call_next(request)
        duration = time.monotonic() - start
        duration_ms = round(duration * 1000, 2)
        path = str(request.url.path)
        status_code = response.status_code

        http_requests_total.labels(method=request.method, path=path, status=status_code).inc()
        http_request_duration_seconds.labels(method=request.method, path=path).observe(duration)

        log_method = logger.warning if status_code >= 500 else logger.info
        log_method(
            'HTTP request',
            method=request.method,
            path=path,
            status_code=status_code,
            duration_ms=duration_ms,
            content_length=response.headers.get('content-length'),
        )
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: FastAPI, settings: Settings) -> None:
        super().__init__(app)
        self._enabled = settings.rate_limit_enabled
        self._settings = settings
        self._limiter: RateLimiter | RedisRateLimiter | None = None

    def _get_limiter(self) -> RateLimiter | RedisRateLimiter:
        if self._limiter is not None:
            return self._limiter

        try:
            from tamilocr_backend.infrastructure.cache.redis import _pool as redis_pool

            if redis_pool is not None:
                from redis.asyncio import Redis

                from tamilocr_backend.security.rate_limit import RedisRateLimiter

                self._limiter = RedisRateLimiter(
                    redis=Redis(connection_pool=redis_pool),
                    default_limit=self._settings.rate_limit_default,
                    window_seconds=self._settings.rate_limit_window_seconds,
                )
                return self._limiter
        except Exception:
            pass

        self._limiter = RateLimiter(
            default_limit=self._settings.rate_limit_default,
            window_seconds=self._settings.rate_limit_window_seconds,
        )
        return self._limiter

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        if not self._enabled:
            return await call_next(request)

        client_ip = request.client.host if request.client else 'unknown'
        user_key = getattr(request.state, 'user_id', None)
        key = f'ratelimit:{user_key or client_ip}'

        limiter = self._get_limiter()
        result = limiter.check(key)
        if hasattr(result, '__await__'):
            allowed, retry_after = await result
        else:
            allowed, retry_after = result

        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    'errors': [
                        {
                            'code': 'RATE_LIMIT_EXCEEDED',
                            'message': 'Too many requests',
                        }
                    ]
                },
                headers={'Retry-After': str(retry_after)},
            )

        response = await call_next(request)
        remaining_result = limiter.get_remaining(key)
        if hasattr(remaining_result, '__await__'):
            remaining = await remaining_result
        else:
            remaining = remaining_result
        response.headers['X-RateLimit-Remaining'] = str(remaining)
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        response = await call_next(request)
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '0'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['Content-Security-Policy'] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; font-src 'self'; connect-src 'self'"
        )
        response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=(), interest-cohort=()'
        response.headers['Cross-Origin-Resource-Policy'] = 'same-origin'
        if request.url.scheme == 'https':
            response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: FastAPI, max_size_mb: int = 50) -> None:
        super().__init__(app)
        self._max_bytes = max_size_mb * 1024 * 1024

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        content_length = request.headers.get('content-length')
        if content_length and int(content_length) > self._max_bytes:
            return JSONResponse(
                status_code=413,
                content={
                    'errors': [
                        {
                            'code': 'PAYLOAD_TOO_LARGE',
                            'message': f'Request body exceeds {self._max_bytes // (1024 * 1024)} MB limit',
                        }
                    ]
                },
            )
        return await call_next(request)


class AnalyticsRecordingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        start = time.monotonic()
        response = await call_next(request)
        duration = time.monotonic() - start

        if request.url.path.startswith(('/v1/', '/api/')):
            try:
                from tamilocr_backend.api.analytics_buffer import analytics_buffer

                event = AnalyticsEventEntity(
                    id=generate_id(),
                    event_type=AnalyticsEventType.API_REQUEST,
                    user_id=getattr(request.state, 'user_id', None),
                    session_id=request.headers.get('X-Session-ID'),
                    ip_address=request.client.host if request.client else None,
                    user_agent=request.headers.get('user-agent'),
                    path=str(request.url.path),
                    method=request.method,
                    status_code=response.status_code,
                    duration_ms=round(duration * 1000, 2),
                    properties={'query_params': dict(request.query_params)},
                    created_at=datetime.now(UTC),
                )
                analytics_buffer.add(event)
            except Exception:
                logger.warning('Analytics queueing failed', path=str(request.url.path), exc_info=True)

        return response


def setup_middleware(app: FastAPI) -> None:
    settings = get_settings()
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(
        RateLimitMiddleware,
        settings=settings,
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(
        RequestSizeLimitMiddleware,
        max_size_mb=settings.api_max_upload_size_mb,
    )
    app.add_middleware(AnalyticsRecordingMiddleware)
