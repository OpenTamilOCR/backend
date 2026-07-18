# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime
from typing import Any

from tamilocr_backend.config.constants import AnalyticsEventType
from tamilocr_backend.domain.value_objects.base import BaseEntity


class AnalyticsEventEntity(BaseEntity):
    event_type: AnalyticsEventType
    user_id: str | None = None
    session_id: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None
    path: str | None = None
    method: str | None = None
    status_code: int | None = None
    duration_ms: float | None = None
    properties: dict[str, Any] = {}
    created_at: datetime
