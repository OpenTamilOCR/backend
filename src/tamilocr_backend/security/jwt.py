# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from jose import JWTError, jwt

from tamilocr_backend.config import Settings
from tamilocr_backend.config.constants import Role


class JWTClaims:
    def __init__(
        self,
        sub: str,
        role: Role,
        token_type: str = 'access',
        exp: datetime | None = None,
        **kwargs: Any,
    ) -> None:
        self.sub = sub
        self.role = role
        self.token_type = token_type
        self.exp = exp
        self.extra = kwargs

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            'sub': self.sub,
            'role': self.role.value,
            'token_type': self.token_type,
        }
        if self.exp:
            result['exp'] = self.exp
        result.update(self.extra)
        return result


def create_access_token(
    subject: str,
    role: Role,
    settings: Settings,
    expires_delta: timedelta | None = None,
    **kwargs: Any,
) -> str:
    expiry = expires_delta or timedelta(minutes=settings.jwt_expiration_minutes)
    expire = datetime.now(UTC) + expiry
    claims = JWTClaims(
        sub=subject,
        role=role,
        token_type='access',
        exp=expire,
        **kwargs,
    )
    return jwt.encode(
        claims.to_dict(),
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )


def create_refresh_token(
    subject: str,
    role: Role,
    settings: Settings,
    expires_delta: timedelta | None = None,
) -> str:
    expiry = expires_delta or timedelta(days=settings.jwt_refresh_expiration_days)
    expire = datetime.now(UTC) + expiry
    claims = JWTClaims(
        sub=subject,
        role=role,
        token_type='refresh',
        exp=expire,
    )
    return jwt.encode(
        claims.to_dict(),
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_token(token: str, settings: Settings) -> JWTClaims:
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        return JWTClaims(
            sub=payload.get('sub', ''),
            role=Role(payload.get('role', 'anonymous')),
            token_type=payload.get('token_type', 'access'),
            exp=payload.get('exp'),
        )
    except JWTError as e:
        from tamilocr_backend.shared.exceptions import InvalidTokenError

        raise InvalidTokenError(detail=str(e)) from e
