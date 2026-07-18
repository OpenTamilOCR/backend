# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import datetime
from typing import Any

from tamilocr_backend.config.constants import KnowledgeSourceType
from tamilocr_backend.infrastructure.integrations.base import BaseProvider, FetchResult
from tamilocr_backend.infrastructure.integrations.http import HttpClient
from tamilocr_backend.infrastructure.logging.setup import get_logger

logger = get_logger(__name__)


class GitHubProvider(BaseProvider):
    def __init__(self, token: str | None = None) -> None:
        super().__init__(name='github', rate_limit_per_minute=30)
        headers = {
            'Accept': 'application/vnd.github.v3+json',
            'User-Agent': 'TamilOCR-Platform/1.0',
        }
        if token:
            headers['Authorization'] = f'Bearer {token}'
        self._http = HttpClient(
            base_url='https://api.github.com',
            default_headers=headers,
            timeout=30.0,
            max_retries=3,
            rate_limit_per_minute=30,
        )

    async def fetch(self, source: str, **_kwargs: Any) -> list[FetchResult]:
        owner, repo = self._parse_repo(source)
        results: list[FetchResult] = []

        items = await self._http.get_json(f'/repos/{owner}/{repo}/releases', params={'per_page': 20})
        for item in items:
            tag = item.get('tag_name', '')
            published = item.get('published_at')
            results.append(
                FetchResult(
                    source_type=KnowledgeSourceType.GITHUB.value,
                    source_name=f'{owner}/{repo}',
                    source_url=f'https://github.com/{owner}/{repo}',
                    external_id=f'release:{tag}',
                    title=f'Release {tag}',
                    content=item.get('body', '') or '',
                    content_type='markdown',
                    url=item.get('html_url', ''),
                    author=item.get('author', {}).get('login') if item.get('author') else None,
                    published_at=datetime.fromisoformat(published) if published else None,
                    tags=['release', owner, repo],
                )
            )

        readme = await self._fetch_readme(owner, repo)
        if readme:
            results.append(readme)

        return results

    async def fetch_one(self, external_id: str, **_kwargs: Any) -> FetchResult | None:  # noqa: ARG002
        return None

    async def search(self, query: str, limit: int = 20, **_kwargs: Any) -> list[FetchResult]:
        items = await self._http.get_json(
            '/search/repositories',
            params={
                'q': query,
                'per_page': min(limit, 100),
                'sort': 'stars',
                'order': 'desc',
            },
        )
        results: list[FetchResult] = []
        for item in items.get('items', [])[:limit]:
            updated = item.get('updated_at')
            results.append(
                FetchResult(
                    source_type=KnowledgeSourceType.GITHUB.value,
                    source_name=item['full_name'],
                    source_url=item['html_url'],
                    external_id=f'repo:{item["id"]}',
                    title=item['name'],
                    content=item.get('description', '') or '',
                    content_type='text',
                    url=item['html_url'],
                    author=item.get('owner', {}).get('login') if item.get('owner') else None,
                    published_at=datetime.fromisoformat(updated) if updated else None,
                    tags=['repository', item.get('language', '')] if item.get('language') else ['repository'],
                )
            )
        return results

    async def validate_source(self, source: str) -> bool:
        try:
            owner, repo = self._parse_repo(source)
            await self._http.get(f'/repos/{owner}/{repo}')
            return True
        except Exception:
            return False

    async def _fetch_readme(self, owner: str, repo: str) -> FetchResult | None:
        try:
            data = await self._http.get_json(
                f'/repos/{owner}/{repo}/readme', headers={'Accept': 'application/vnd.github.raw+json'}
            )
            content = data if isinstance(data, str) else data.get('content', '')
            return FetchResult(
                source_type=KnowledgeSourceType.GITHUB.value,
                source_name=f'{owner}/{repo}',
                source_url=f'https://github.com/{owner}/{repo}',
                external_id='readme',
                title=f'{repo} README',
                content=content,
                content_type='markdown',
                url=f'https://github.com/{owner}/{repo}#readme',
                tags=['documentation', owner, repo],
            )
        except Exception:
            return None

    @staticmethod
    def _parse_repo(source: str) -> tuple[str, str]:
        parts = source.strip('/').split('/')
        if len(parts) < 2:
            raise ValueError(f'Invalid GitHub source: {source}. Expected "owner/repo"')
        return parts[-2], parts[-1]
