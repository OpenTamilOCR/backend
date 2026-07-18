# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import time
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from tamilocr_backend.config import Settings, get_settings
from tamilocr_backend.config.constants import AnalyticsEventType
from tamilocr_backend.domain.entities.analytics import AnalyticsEventEntity
from tamilocr_backend.infrastructure.database.session import session_makers
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.infrastructure.repositories.analytics_repository import (
    SQLAnalyticsEventRepository,
)
from tamilocr_backend.security.rate_limit import RateLimiter

logger = get_logger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        request_id = request.headers.get('X-Request-ID', uuid.uuid4().hex)
        response = await call_next(request)
        response.headers['X-Request-ID'] = request_id
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        start = time.monotonic()
        response = await call_next(request)
        duration = time.monotonic() - start

        logger.info(
            'HTTP request',
            method=request.method,
            path=str(request.url.path),
            status_code=response.status_code,
            duration_ms=round(duration * 1000, 2),
            content_length=response.headers.get('content-length'),
        )
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: FastAPI, settings: Settings) -> None:
        super().__init__(app)
        self._limiter = RateLimiter(
            default_limit=settings.rate_limit_default,
            window_seconds=settings.rate_limit_window_seconds,
        )
        self._enabled = settings.rate_limit_enabled

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        if not self._enabled:
            return await call_next(request)

        client_ip = request.client.host if request.client else 'unknown'
        user_key = getattr(request.state, 'user_id', None)
        key = f'ratelimit:{user_key or client_ip}'

        allowed, retry_after = self._limiter.check(key)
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
        remaining = self._limiter.get_remaining(key)
        response.headers['X-RateLimit-Remaining'] = str(remaining)
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        response = await call_next(request)
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '0'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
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
                maker = session_makers.get('default')
                if maker:
                    async with maker() as session:
                        repo = SQLAnalyticsEventRepository(session)
                        event = AnalyticsEventEntity(
                            id=uuid.uuid4().hex,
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
                        await repo.create(event)
            except Exception:
                pass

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
