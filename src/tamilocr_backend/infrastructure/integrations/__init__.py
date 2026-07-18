# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from tamilocr_backend.infrastructure.integrations.arxiv import ArXivProvider
from tamilocr_backend.infrastructure.integrations.base import (
    BaseProvider,
    FetchResult,
    ProviderError,
)
from tamilocr_backend.infrastructure.integrations.github import GitHubProvider
from tamilocr_backend.infrastructure.integrations.huggingface import HuggingFaceProvider
from tamilocr_backend.infrastructure.integrations.registry import ProviderRegistry
from tamilocr_backend.infrastructure.integrations.rss import RSSFeedProvider

__all__ = [
    'BaseProvider',
    'FetchResult',
    'ProviderError',
    'ProviderRegistry',
    'GitHubProvider',
    'HuggingFaceProvider',
    'ArXivProvider',
    'RSSFeedProvider',
]
