# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Any
from urllib.parse import urlparse

from tamilocr_backend.config.constants import KnowledgeSourceType
from tamilocr_backend.infrastructure.integrations.base import BaseProvider, FetchResult
from tamilocr_backend.infrastructure.integrations.http import HttpClient
from tamilocr_backend.infrastructure.logging.setup import get_logger

logger = get_logger(__name__)


class RSSFeedProvider(BaseProvider):
    def __init__(self) -> None:
        super().__init__(name='rss', rate_limit_per_minute=60)

    async def fetch(self, source: str, **kwargs: Any) -> list[FetchResult]:
        http = HttpClient(
            base_url='',
            timeout=kwargs.get('timeout', 30.0),
            max_retries=2,
            rate_limit_per_minute=60,
        )
        response = await http.get(source)
        return self._parse_feed(response.text, source)

    async def fetch_one(self, external_id: str, **_kwargs: Any) -> FetchResult | None:  # noqa: ARG002
        return None

    async def search(self, query: str, limit: int = 20, **_kwargs: Any) -> list[FetchResult]:  # noqa: ARG002
        return []

    async def validate_source(self, source: str) -> bool:
        try:
            result = urlparse(source)
            return bool(result.scheme and result.netloc)
        except Exception:
            return False

    def _parse_feed(self, xml_data: str, feed_url: str) -> list[FetchResult]:
        root = ET.fromstring(xml_data)
        results: list[FetchResult] = []

        is_rss = root.tag == 'rss'
        if is_rss:
            channel = root.find('channel')
            if channel is None:
                return results
            feed_title = channel.findtext('title', '')
            feed_link = channel.findtext('link', feed_url)
            for item in channel.findall('item'):
                result = self._parse_rss_item(item, feed_title, feed_link)
                if result:
                    results.append(result)
        else:
            ns = {'atom': 'http://www.w3.org/2005/Atom'}
            feed_title_el = root.find('atom:title', ns)
            feed_title = feed_title_el.text if feed_title_el is not None else ''
            feed_link_el = root.find('atom:link', ns)
            feed_link = feed_link_el.get('href', feed_url) if feed_link_el is not None else feed_url
            for entry in root.findall('atom:entry', ns):
                result = self._parse_atom_entry(entry, feed_title, feed_link, ns)
                if result:
                    results.append(result)

        return results

    def _parse_rss_item(self, item: ET.Element, feed_title: str, feed_link: str) -> FetchResult | None:
        title = item.findtext('title', '')
        link = item.findtext('link', '')
        description = item.findtext('description', '')
        author = item.findtext('author', '') or item.findtext(
            'dc:creator', '', namespaces={'dc': 'http://purl.org/dc/elements/1.1/'}
        )
        pub_date_str = item.findtext('pubDate', '')
        guid = item.findtext('guid', '')
        categories = item.findall('category')

        tags = [cat.text for cat in categories if cat.text] if categories else []

        published_at = self._parse_date(pub_date_str) if pub_date_str else None

        return FetchResult(
            source_type=KnowledgeSourceType.RSS_FEED.value,
            source_name=feed_title,
            source_url=feed_link,
            external_id=guid or link,
            title=title,
            content=description,
            content_type='html',
            url=link,
            author=author or None,
            published_at=published_at,
            tags=tags,
        )

    def _parse_atom_entry(
        self, entry: ET.Element, feed_title: str, feed_link: str, ns: dict[str, str]
    ) -> FetchResult | None:
        title_el = entry.find('atom:title', ns)
        title = title_el.text if title_el is not None else ''

        link_el = entry.find('atom:link', ns)
        link = link_el.get('href', '') if link_el is not None else ''

        content_el = entry.find('atom:content', ns) or entry.find('atom:summary', ns)
        content = content_el.text if content_el is not None else ''

        author_el = entry.find('atom:author/atom:name', ns)
        author = author_el.text if author_el is not None else ''

        published_el = entry.find('atom:published', ns) or entry.find('atom:updated', ns)
        published_at = (
            datetime.fromisoformat(published_el.text.replace('Z', '+00:00'))
            if published_el is not None and published_el.text
            else None
        )

        id_el = entry.find('atom:id', ns)
        eid = id_el.text if id_el is not None else link

        return FetchResult(
            source_type=KnowledgeSourceType.RSS_FEED.value,
            source_name=feed_title,
            source_url=feed_link,
            external_id=eid,
            title=title,
            content=content,
            content_type='html',
            url=link,
            author=author or None,
            published_at=published_at,
        )

    @staticmethod
    def _parse_date(date_str: str) -> datetime | None:
        from email.utils import parsedate_to_datetime

        try:
            return parsedate_to_datetime(date_str)
        except Exception:
            return None
