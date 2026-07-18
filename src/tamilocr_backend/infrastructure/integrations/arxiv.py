# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any

from tamilocr_backend.config.constants import KnowledgeSourceType
from tamilocr_backend.infrastructure.integrations.base import BaseProvider, FetchResult
from tamilocr_backend.infrastructure.integrations.http import HttpClient
from tamilocr_backend.infrastructure.logging.setup import get_logger

logger = get_logger(__name__)

ARXIV_API = 'https://export.arxiv.org/api'
ARXIV_SEARCH = 'https://export.arxiv.org/api/query'


class ArXivProvider(BaseProvider):
    def __init__(self) -> None:
        super().__init__(name='arxiv', rate_limit_per_minute=10)
        self._http = HttpClient(
            base_url=ARXIV_API,
            timeout=30.0,
            max_retries=3,
            rate_limit_per_minute=10,
        )

    async def fetch(self, source: str, **kwargs: Any) -> list[FetchResult]:
        search_query = kwargs.get('query', source)
        max_results = kwargs.get('limit', 20)
        url = (
            f'{ARXIV_SEARCH}?search_query=all:{search_query}'
            f'&max_results={max_results}&sortBy=submittedDate&sortOrder=descending'
        )

        response = await self._http.get(url.lstrip('/'))
        return self._parse_feed(response.text)

    async def fetch_one(self, external_id: str, **_kwargs: Any) -> FetchResult | None:
        arxiv_id = external_id.replace('arxiv:', '').strip()
        url = f'{ARXIV_SEARCH}?id_list={arxiv_id}'
        try:
            response = await self._http.get(url.lstrip('/'))
            results = self._parse_feed(response.text)
            return results[0] if results else None
        except Exception:
            return None

    async def search(self, query: str, limit: int = 20, **_kwargs: Any) -> list[FetchResult]:
        return await self.fetch(query, query=query, limit=limit)

    async def validate_source(self, source: str) -> bool:
        return bool(source.strip())

    def _parse_feed(self, xml_data: str) -> list[FetchResult]:
        ns = {'atom': 'http://www.w3.org/2005/Atom', 'arxiv': 'http://arxiv.org/schemas/atom'}
        root = ET.fromstring(xml_data)
        results: list[FetchResult] = []

        for entry in root.findall('atom:entry', ns):
            eid = entry.find('atom:id', ns)
            title = entry.find('atom:title', ns)
            summary = entry.find('atom:summary', ns)
            published = entry.find('atom:published', ns)
            link = entry.find('atom:link', ns)
            authors = entry.findall('atom:author/atom:name', ns)
            categories = entry.findall('atom:category', ns)

            abs_url = link.get('href') if link is not None else ''
            arxiv_id = (eid.text or '').split('/abs/')[-1] if eid is not None else ''
            author_names = [a.text or '' for a in authors if a.text]

            tags = []
            for cat in categories:
                term = cat.get('term', '')
                if term:
                    tags.append(term)

            results.append(
                FetchResult(
                    source_type=KnowledgeSourceType.ARXIV.value,
                    source_name='arXiv',
                    source_url='https://arxiv.org',
                    external_id=f'arxiv:{arxiv_id}',
                    title=(title.text or '').replace('\n', ' ').strip(),
                    content=(summary.text or '').replace('\n', ' ').strip(),
                    content_type='text',
                    url=abs_url,
                    author=', '.join(author_names) if author_names else None,
                    summary=(summary.text or '').replace('\n', ' ').strip()[:500],
                    published_at=datetime.fromisoformat(published.text.replace('Z', '+00:00'))
                    if published is not None and published.text
                    else None,
                    tags=['research', 'paper'] + tags,
                )
            )

        return results
