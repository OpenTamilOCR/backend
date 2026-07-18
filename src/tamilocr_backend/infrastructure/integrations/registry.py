# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from typing import Any

from tamilocr_backend.infrastructure.integrations.base import BaseProvider
from tamilocr_backend.infrastructure.logging.setup import get_logger

logger = get_logger(__name__)


class ProviderRegistry:
    _instance: ProviderRegistry | None = None

    def __init__(self) -> None:
        self._providers: dict[str, BaseProvider] = {}

    @classmethod
    def get_instance(cls) -> ProviderRegistry:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def register(self, provider: BaseProvider) -> None:
        self._providers[provider.name] = provider
        logger.info('Provider registered', provider=provider.name)

    def get(self, name: str) -> BaseProvider | None:
        return self._providers.get(name)

    def get_required(self, name: str) -> BaseProvider:
        provider = self._providers.get(name)
        if provider is None:
            raise KeyError(f'Provider "{name}" is not registered')
        return provider

    def list_providers(self) -> dict[str, dict[str, Any]]:
        return {
            name: {
                'name': provider.name,
                'supported_sync_intervals': [s.value for s in provider.supported_sync_intervals],
            }
            for name, provider in self._providers.items()
        }

    def unregister(self, name: str) -> None:
        self._providers.pop(name, None)
        logger.info('Provider unregistered', provider=name)

    def clear(self) -> None:
        self._providers.clear()

    @classmethod
    def reset(cls) -> None:
        if cls._instance:
            cls._instance.clear()
            cls._instance = None
