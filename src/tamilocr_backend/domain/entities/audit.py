# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime
from typing import Any

from tamilocr_backend.domain.value_objects.base import BaseEntity


class AuditEntryEntity(BaseEntity):
    event_type: str
    aggregate_type: str
    aggregate_id: str
    actor_id: str | None = None
    action: str
    changes: dict[str, Any] = {}
    ip_address: str | None = None
    user_agent: str | None = None
    created_at: datetime
