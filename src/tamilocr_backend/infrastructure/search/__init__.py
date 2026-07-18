# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from tamilocr_backend.domain.services.search import SearchBackend
from tamilocr_backend.infrastructure.search.postgres import PostgresSearchBackend


def create_search_backend(session: AsyncSession) -> SearchBackend:
    return PostgresSearchBackend(session)
