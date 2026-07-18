# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime

from tamilocr_backend.config.constants import Role
from tamilocr_backend.domain.value_objects.base import BaseEntity


class UserEntity(BaseEntity):
    username: str
    email: str
    hashed_password: str
    role: Role = Role.USER
    is_active: bool = True
    is_verified: bool = False
    display_name: str | None = None
    api_key_hash: str | None = None
    last_login_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
