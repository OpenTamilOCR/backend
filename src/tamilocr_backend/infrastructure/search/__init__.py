from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from tamilocr_backend.config import Settings, get_settings
from tamilocr_backend.domain.services.search import SearchBackend
from tamilocr_backend.infrastructure.logging.setup import get_logger

logger = get_logger(__name__)


def create_search_backend(session: AsyncSession, settings: Settings | None = None) -> SearchBackend:
    if settings is None:
        settings = get_settings()

    if settings.search_backend == 'postgres':
        from tamilocr_backend.infrastructure.search.postgres import PostgresSearchBackend

        return PostgresSearchBackend(session)

    msg = f'Unsupported search backend: {settings.search_backend!r}. Supported: postgres'
    raise ValueError(msg)
