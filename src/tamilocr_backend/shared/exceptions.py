# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import Any


class AppError(Exception):
    status_code: int = 500
    code: str = 'INTERNAL_ERROR'
    message: str = 'An unexpected error occurred'
    detail: str | None = None
    field: str | None = None

    def __init__(
        self,
        message: str | None = None,
        detail: str | None = None,
        field: str | None = None,
        status_code: int | None = None,
    ) -> None:
        if message:
            self.message = message
        if detail:
            self.detail = detail
        if field:
            self.field = field
        if status_code:
            self.status_code = status_code
        super().__init__(self.message)

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            'code': self.code,
            'message': self.message,
        }
        if self.detail:
            result['detail'] = self.detail
        if self.field:
            result['field'] = self.field
        return result


class ValidationError(AppError):
    status_code = 400
    code = 'VALIDATION_ERROR'
    message = 'Request validation failed'


class InvalidFormatError(AppError):
    status_code = 400
    code = 'INVALID_FORMAT'
    message = 'Unsupported content format'


class MissingFieldError(AppError):
    status_code = 400
    code = 'MISSING_FIELD'
    message = 'Required field is missing'


class AuthenticationError(AppError):
    status_code = 401
    code = 'AUTHENTICATION_REQUIRED'
    message = 'Authentication required'


class InvalidTokenError(AppError):
    status_code = 401
    code = 'INVALID_TOKEN'
    message = 'Invalid or expired token'


class ForbiddenError(AppError):
    status_code = 403
    code = 'FORBIDDEN'
    message = 'Insufficient permissions'


class NotFoundError(AppError):
    status_code = 404
    code = 'NOT_FOUND'
    message = 'Resource not found'


class ConflictError(AppError):
    status_code = 409
    code = 'CONFLICT'
    message = 'Resource conflict'


class PayloadTooLargeError(AppError):
    status_code = 413
    code = 'PAYLOAD_TOO_LARGE'
    message = 'Request body exceeds size limit'


class RateLimitError(AppError):
    status_code = 429
    code = 'RATE_LIMIT_EXCEEDED'
    message = 'Too many requests'


class ServiceUnavailableError(AppError):
    status_code = 503
    code = 'SERVICE_UNAVAILABLE'
    message = 'Service temporarily unavailable'
