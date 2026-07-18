# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.shared.exceptions import AppError

logger = get_logger(__name__)


def setup_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
        logger.warning(
            'Application error',
            error_code=exc.code,
            error_message=exc.message,
            path=str(request.url.path),
            method=request.method,
        )
        request_id = request.headers.get('X-Request-ID', '')
        timestamp = datetime.now(UTC).isoformat()
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_response(exc, request_id, timestamp),
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:  # noqa: ARG001
        logger.exception(
            'Unhandled exception',
            path=str(request.url.path),
            method=request.method,
        )
        return JSONResponse(
            status_code=500,
            content={
                'errors': [
                    {
                        'code': 'INTERNAL_ERROR',
                        'message': 'An unexpected error occurred',
                    }
                ],
                'meta': {
                    'request_id': request.headers.get('X-Request-ID', ''),
                    'timestamp': datetime.now(UTC).isoformat(),
                },
            },
        )


def _error_response(exc: AppError, request_id: str = '', timestamp: str = '') -> dict[str, Any]:
    error: dict[str, Any] = {
        'code': exc.code,
        'message': exc.message,
    }
    if exc.detail:
        error['detail'] = exc.detail
    if exc.field:
        error['field'] = exc.field
    return {
        'errors': [error],
        'meta': {
            'request_id': request_id,
            'timestamp': timestamp,
        },
    }
