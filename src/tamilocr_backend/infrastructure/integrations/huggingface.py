# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime
from typing import Any

from tamilocr_backend.config.constants import KnowledgeSourceType
from tamilocr_backend.infrastructure.integrations.base import BaseProvider, FetchResult
from tamilocr_backend.infrastructure.integrations.http import HttpClient

HF_API = 'https://huggingface.co/api'


class HuggingFaceProvider(BaseProvider):
    def __init__(self, token: str | None = None) -> None:
        super().__init__(name='huggingface', rate_limit_per_minute=20)
        headers = {'User-Agent': 'TamilOCR-Platform/1.0'}
        if token:
            headers['Authorization'] = f'Bearer {token}'
        self._http = HttpClient(
            base_url=HF_API,
            default_headers=headers,
            timeout=30.0,
            max_retries=3,
            rate_limit_per_minute=20,
        )

    async def fetch(self, source: str, **_kwargs: Any) -> list[FetchResult]:
        results: list[FetchResult] = []

        if '/datasets/' in source:
            items = await self._http.get_json(f'/datasets/{source.replace("/datasets/", "")}')
            results.append(self._model_to_result(items, 'dataset'))
        else:
            items = await self._http.get_json(f'/models/{source.strip("/")}')
            results.append(self._model_to_result(items, 'model'))

        return results

    async def fetch_one(self, external_id: str, **_kwargs: Any) -> FetchResult | None:  # noqa: ARG002
        return None

    async def search(self, query: str, limit: int = 20, **_kwargs: Any) -> list[FetchResult]:
        results: list[FetchResult] = []

        models = await self._http.get_json(
            '/models', params={'search': query, 'sort': 'downloads', 'direction': '-1', 'limit': min(limit, 100)}
        )
        for item in models[:limit]:
            results.append(self._model_to_result(item, 'model'))

        datasets = await self._http.get_json(
            '/datasets', params={'search': query, 'sort': 'downloads', 'direction': '-1', 'limit': min(limit, 100)}
        )
        for item in datasets[:limit]:
            results.append(self._model_to_result(item, 'dataset'))

        return results

    async def validate_source(self, source: str) -> bool:
        try:
            path = source.strip('/')
            await self._http.get_json(f'/models/{path}')
            return True
        except Exception:
            try:
                path = source.replace('/datasets/', '')
                await self._http.get_json(f'/datasets/{path}')
                return True
            except Exception:
                return False

    def _model_to_result(self, item: dict[str, Any], item_type: str) -> FetchResult:
        updated = item.get('lastModified') or item.get('createdAt')
        return FetchResult(
            source_type=KnowledgeSourceType.HUGGING_FACE.value,
            source_name=item.get('id', ''),
            source_url=f'https://huggingface.co/{item.get("id", "")}',
            external_id=f'{item_type}:{item.get("id", "")}',
            title=item.get('id', '').split('/')[-1],
            content=item.get('description', '') or '',
            content_type='text',
            url=f'https://huggingface.co/{item.get("id", "")}',
            author=item.get('author') or item.get('id', '').split('/')[0] if '/' in item.get('id', '') else None,
            published_at=datetime.fromisoformat(updated.replace('Z', '+00:00')) if updated else None,
            tags=[item_type, 'huggingface', *(item.get('tags', []) or [])],
        )
