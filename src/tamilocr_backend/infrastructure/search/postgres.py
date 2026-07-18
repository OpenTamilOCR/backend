from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DDL, DateTime, Float, Index, String, Text, event, text
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from tamilocr_backend.domain.services.search import SearchBackend, SearchDocument, SearchQuery, SearchResult
from tamilocr_backend.infrastructure.database.base import Base
from tamilocr_backend.infrastructure.logging.setup import get_logger

logger = get_logger(__name__)

TSVECTOR_TRIGGER_NAME = 'search_vector_update'
TSVECTOR_FUNCTION_NAME = 'search_vector_trigger'


class SearchEntryModel(Base):
    __tablename__ = 'search_entries'

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    content_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    content: Mapped[str] = mapped_column(Text, default='')
    url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    tags: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    author: Mapped[str | None] = mapped_column(String(256), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    extra_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    search_vector: Mapped[str | None] = mapped_column(TSVECTOR, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    __table_args__ = (Index('ix_search_entries_vector', 'search_vector', postgresql_using='gin'),)


_trigger_ddl = DDL(
    f"""
    CREATE OR REPLACE FUNCTION {TSVECTOR_FUNCTION_NAME}() RETURNS trigger AS $$
    BEGIN
        NEW.search_vector := to_tsvector('simple', COALESCE(NEW.title, '') || ' ' || COALESCE(NEW.content, ''));
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;

    DROP TRIGGER IF EXISTS {TSVECTOR_TRIGGER_NAME} ON search_entries;
    CREATE TRIGGER {TSVECTOR_TRIGGER_NAME}
        BEFORE INSERT OR UPDATE ON search_entries
        FOR EACH ROW EXECUTE FUNCTION {TSVECTOR_FUNCTION_NAME}();
    """
)

event.listen(SearchEntryModel.__table__, 'after_create', _trigger_ddl)


class PostgresSearchBackend(SearchBackend):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def index(self, document: SearchDocument) -> None:
        stmt = text(
            """
            INSERT INTO search_entries (
                id, content_type, title, content, url, description,
                tags, author, published_at, score, extra_metadata,
                created_at, updated_at
            ) VALUES (
                :id, :content_type, :title, :content, :url, :description,
                :tags::jsonb, :author, :published_at, :score, :extra_metadata::jsonb,
                :created_at, :updated_at
            )
            ON CONFLICT (id) DO UPDATE SET
                content_type = EXCLUDED.content_type,
                title = EXCLUDED.title,
                content = EXCLUDED.content,
                url = EXCLUDED.url,
                description = EXCLUDED.description,
                tags = EXCLUDED.tags,
                author = EXCLUDED.author,
                published_at = EXCLUDED.published_at,
                score = EXCLUDED.score,
                extra_metadata = EXCLUDED.extra_metadata,
                updated_at = EXCLUDED.updated_at
            """
        )
        now = datetime.now()
        await self._session.execute(
            stmt,
            {
                'id': document.id,
                'content_type': document.content_type,
                'title': document.title,
                'content': document.content,
                'url': document.url,
                'description': document.description,
                'tags': document.tags,
                'author': document.author,
                'published_at': document.published_at,
                'score': document.score,
                'extra_metadata': document.metadata,
                'created_at': now,
                'updated_at': now,
            },
        )
        await self._session.commit()

    async def bulk_index(self, documents: list[SearchDocument]) -> None:
        if not documents:
            return
        now = datetime.now()
        for doc in documents:
            stmt = text(
                """
                INSERT INTO search_entries (
                    id, content_type, title, content, url, description,
                    tags, author, published_at, score, extra_metadata,
                    created_at, updated_at
                ) VALUES (
                    :id, :content_type, :title, :content, :url, :description,
                    :tags::jsonb, :author, :published_at, :score, :extra_metadata::jsonb,
                    :created_at, :updated_at
                )
                ON CONFLICT (id) DO UPDATE SET
                    content_type = EXCLUDED.content_type,
                    title = EXCLUDED.title,
                    content = EXCLUDED.content,
                    url = EXCLUDED.url,
                    description = EXCLUDED.description,
                    tags = EXCLUDED.tags,
                    author = EXCLUDED.author,
                    published_at = EXCLUDED.published_at,
                    score = EXCLUDED.score,
                    extra_metadata = EXCLUDED.extra_metadata,
                    updated_at = EXCLUDED.updated_at
                """
            )
            await self._session.execute(
                stmt,
                {
                    'id': doc.id,
                    'content_type': doc.content_type,
                    'title': doc.title,
                    'content': doc.content,
                    'url': doc.url,
                    'description': doc.description,
                    'tags': doc.tags,
                    'author': doc.author,
                    'published_at': doc.published_at,
                    'score': doc.score,
                    'extra_metadata': doc.metadata,
                    'created_at': now,
                    'updated_at': now,
                },
            )
        await self._session.commit()

    async def search(self, query: SearchQuery) -> SearchResult:
        conditions = ['search_vector @@ plainto_tsquery(:query)']
        params: dict[str, Any] = {'query': query.q}

        if query.content_types:
            placeholders = [f':ct_{i}' for i in range(len(query.content_types))]
            conditions.append(f'content_type IN ({",".join(placeholders)})')
            for i, ct in enumerate(query.content_types):
                params[f'ct_{i}'] = ct

        if query.tags:
            tag_conditions = []
            for i, tag in enumerate(query.tags):
                tag_conditions.append(f'tags @> :tag_{i}::jsonb')
                params[f'tag_{i}'] = [tag]
            conditions.append('(' + ' OR '.join(tag_conditions) + ')')

        if query.author:
            conditions.append('author = :author')
            params['author'] = query.author

        where_clause = ' AND '.join(conditions)

        count_sql = f'SELECT COUNT(*) FROM search_entries WHERE {where_clause}'
        count_result = await self._session.execute(text(count_sql), params)
        total = count_result.scalar() or 0

        order = 'ts_rank(search_vector, plainto_tsquery(:query)) DESC'
        if query.sort == 'date':
            order = 'published_at DESC NULLS LAST'
        elif query.sort == 'title':
            order = 'title ASC'

        data_sql = f"""
            SELECT id, content_type, title, content, url, description,
                   tags, author, published_at, score, extra_metadata,
                   ts_rank(search_vector, plainto_tsquery(:query)) as rank
            FROM search_entries
            WHERE {where_clause}
            ORDER BY {order}
            OFFSET :offset LIMIT :limit
        """
        params['offset'] = query.offset
        params['limit'] = query.limit

        data_result = await self._session.execute(text(data_sql), params)
        rows = data_result.fetchall()

        items = [
            SearchDocument(
                id=row.id,
                title=row.title,
                content=row.content or '',
                content_type=row.content_type,
                url=row.url,
                description=row.description,
                tags=row.tags or [],
                author=row.author,
                published_at=row.published_at,
                score=float(row.rank) if row.rank else row.score,
                metadata=row.extra_metadata or {},
            )
            for row in rows
        ]

        return SearchResult(total=total, items=items, offset=query.offset, limit=query.limit, query=query.q)

    async def delete(self, document_id: str) -> None:
        stmt = text('DELETE FROM search_entries WHERE id = :id')
        await self._session.execute(stmt, {'id': document_id})
        await self._session.commit()

    async def clear_index(self, content_type: str | None = None) -> None:
        if content_type:
            stmt = text('DELETE FROM search_entries WHERE content_type = :content_type')
            await self._session.execute(stmt, {'content_type': content_type})
        else:
            stmt = text('DELETE FROM search_entries')
            await self._session.execute(stmt)
        await self._session.commit()

    async def health_check(self) -> bool:
        try:
            await self._session.execute(text('SELECT 1'))
            return True
        except Exception as exc:
            logger.error('Search backend health check failed', error=str(exc))
            return False
