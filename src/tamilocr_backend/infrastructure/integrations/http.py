# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import asyncio
import time
from typing import Any

import httpx

from tamilocr_backend.infrastructure.logging.setup import get_logger

logger = get_logger(__name__)


class HttpClient:
    def __init__(
        self,
        base_url: str = '',
        default_headers: dict[str, str] | None = None,
        timeout: float = 30.0,
        max_retries: int = 3,
        rate_limit_per_minute: int = 30,
    ) -> None:
        self._base_url = base_url.rstrip('/')
        self._default_headers = default_headers or {}
        self._timeout = timeout
        self._max_retries = max_retries
        self._rate_limit_per_minute = rate_limit_per_minute
        self._request_timestamps: list[float] = []
        self._lock = asyncio.Lock()

    async def _check_rate_limit(self) -> None:
        async with self._lock:
            now = time.monotonic()
            window = 60.0
            self._request_timestamps = [t for t in self._request_timestamps if now - t < window]
            if len(self._request_timestamps) >= self._rate_limit_per_minute:
                sleep_for = self._request_timestamps[0] + window - now
                if sleep_for > 0:
                    logger.warning('Rate limit reached, sleeping', seconds=round(sleep_for, 2))
                    await asyncio.sleep(sleep_for)
            self._request_timestamps.append(now)

    async def get(
        self, path: str, params: dict[str, Any] | None = None, headers: dict[str, str] | None = None
    ) -> httpx.Response:
        await self._check_rate_limit()
        merged_headers = {**self._default_headers, **(headers or {})}
        url = f'{self._base_url}/{path.lstrip("/")}'

        last_error: Exception | None = None
        for attempt in range(self._max_retries):
            try:
                async with httpx.AsyncClient(timeout=self._timeout) as client:
                    response = await client.get(url, params=params, headers=merged_headers)
                    response.raise_for_status()
                    return response
            except httpx.HTTPStatusError as e:
                if e.response.status_code in (429, 503) and attempt < self._max_retries - 1:
                    wait = 2**attempt
                    logger.warning('Rate limited, retrying', attempt=attempt + 1, wait=wait)
                    await asyncio.sleep(wait)
                    continue
                raise
            except (httpx.TimeoutException, httpx.ConnectError) as e:
                last_error = e
                if attempt < self._max_retries - 1:
                    wait = 2**attempt
                    logger.warning('Request failed, retrying', attempt=attempt + 1, wait=wait)
                    await asyncio.sleep(wait)
                    continue
                raise

        raise last_error or httpx.RequestError('Request failed after retries')

    async def get_json(
        self, path: str, params: dict[str, Any] | None = None, headers: dict[str, str] | None = None
    ) -> Any:
        response = await self.get(path, params=params, headers=headers)
        return response.json()
