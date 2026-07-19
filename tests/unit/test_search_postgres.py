from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from tamilocr_backend.domain.services.search import SearchDocument, SearchQuery
from tamilocr_backend.infrastructure.search.postgres import PostgresSearchBackend


@pytest.fixture
def session():
    return AsyncMock()


@pytest.fixture
def search_backend(session):
    return PostgresSearchBackend(session)


@pytest.mark.asyncio
async def test_index_document(search_backend, session):
    session.execute.return_value = MagicMock()
    session.commit = AsyncMock()

    doc = SearchDocument(
        id='doc-1',
        title='Test Document',
        content='Test content',
        content_type='documentation',
        tags=['tamil', 'ocr'],
        author='author-1',
        published_at=datetime.now(UTC),
    )
    await search_backend.index(doc)
    assert session.execute.called
    assert session.commit.called


@pytest.mark.asyncio
async def test_bulk_index_empty(search_backend):
    await search_backend.bulk_index([])


@pytest.mark.asyncio
async def test_bulk_index_documents(search_backend, session):
    session.execute.return_value = MagicMock()
    session.commit = AsyncMock()

    docs = [
        SearchDocument(id='1', title='A', content='Content A', content_type='doc'),
        SearchDocument(id='2', title='B', content='Content B', content_type='doc'),
    ]
    await search_backend.bulk_index(docs)
    assert session.commit.called


@pytest.mark.asyncio
async def test_search(search_backend, session):
    mock_result = MagicMock()
    mock_result.scalar.return_value = 2
    mock_fetch = MagicMock()
    mock_fetch.fetchall.return_value = [
        MagicMock(
            id='doc-1',
            title='Doc 1',
            content='Content 1',
            content_type='doc',
            url=None,
            description=None,
            tags=None,
            author=None,
            published_at=None,
            rank=0.5,
            score=0.0,
            extra_metadata=None,
        ),
        MagicMock(
            id='doc-2',
            title='Doc 2',
            content='Content 2',
            content_type='doc',
            url=None,
            description=None,
            tags=None,
            author=None,
            published_at=None,
            rank=0.3,
            score=0.0,
            extra_metadata=None,
        ),
    ]
    session.execute = AsyncMock(side_effect=[mock_result, mock_fetch])

    query = SearchQuery(q='tamil ocr', offset=0, limit=20)
    result = await search_backend.search(query)
    assert result.total == 2
    assert len(result.items) == 2
    assert result.query == 'tamil ocr'


@pytest.mark.asyncio
async def test_search_with_filters(search_backend, session):
    mock_result = MagicMock()
    mock_result.scalar.return_value = 0
    mock_fetch = MagicMock()
    mock_fetch.fetchall.return_value = []

    session.execute = AsyncMock(side_effect=[mock_result, mock_fetch])

    query = SearchQuery(
        q='tamil',
        content_types=['doc'],
        tags=['ocr'],
        author='author-1',
        sort='date',
        offset=0,
        limit=10,
    )
    result = await search_backend.search(query)
    assert result.total == 0


@pytest.mark.asyncio
async def test_delete(search_backend, session):
    session.execute = AsyncMock()
    session.commit = AsyncMock()

    await search_backend.delete('doc-1')
    assert session.execute.called
    assert session.commit.called


@pytest.mark.asyncio
async def test_clear_index(search_backend, session):
    session.execute = AsyncMock()
    session.commit = AsyncMock()

    await search_backend.clear_index()
    assert session.execute.called
    assert session.commit.called


@pytest.mark.asyncio
async def test_clear_index_by_type(search_backend, session):
    session.execute = AsyncMock()
    session.commit = AsyncMock()

    await search_backend.clear_index(content_type='doc')
    assert session.execute.called


@pytest.mark.asyncio
async def test_health_check_success(search_backend, session):
    session.execute = AsyncMock()
    assert await search_backend.health_check() is True


@pytest.mark.asyncio
async def test_health_check_failure(search_backend, session):
    session.execute = AsyncMock(side_effect=Exception('DB down'))
    assert await search_backend.health_check() is False
