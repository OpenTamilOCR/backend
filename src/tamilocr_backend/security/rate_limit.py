# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import time
from collections import defaultdict


class RateLimiter:
    def __init__(self, default_limit: int = 60, window_seconds: int = 60) -> None:
        self.default_limit = default_limit
        self.window_seconds = window_seconds
        self._buckets: dict[str, list[float]] = defaultdict(list)

    def check(self, key: str, limit: int | None = None, window: int | None = None) -> tuple[bool, int]:
        max_requests = limit or self.default_limit
        time_window = window or self.window_seconds
        now = time.time()
        cutoff = now - time_window

        bucket = self._buckets[key]
        bucket[:] = [t for t in bucket if t > cutoff]

        if len(bucket) >= max_requests:
            return False, int(bucket[0] + time_window - now)

        bucket.append(now)
        return True, 0

    def get_remaining(self, key: str, limit: int | None = None, window: int | None = None) -> int:
        max_requests = limit or self.default_limit
        time_window = window or self.window_seconds
        cutoff = time.time() - time_window
        bucket = self._buckets[key]
        bucket[:] = [t for t in bucket if t > cutoff]
        return max(0, max_requests - len(bucket))
