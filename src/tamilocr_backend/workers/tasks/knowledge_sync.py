# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from tamilocr_backend.config.constants import SyncInterval
from tamilocr_backend.domain.entities.knowledge import KnowledgeSourceEntity
from tamilocr_backend.infrastructure.database.models.knowledge import (
    KnowledgeArticleModel,
    KnowledgeSourceModel,
    KnowledgeVersionModel,
)
from tamilocr_backend.infrastructure.integrations import ProviderRegistry
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.shared.utils import generate_id
from tamilocr_backend.workers.base import BaseTask
from tamilocr_backend.workers.celery_app import celery_app

logger = get_logger(__name__)

SYNC_INTERVAL_MAP: dict[SyncInterval, int] = {
    SyncInterval.HOURLY: 3600,
    SyncInterval.DAILY: 86400,
    SyncInterval.WEEKLY: 604800,
}


@celery_app.task(
    bind=True,
    base=BaseTask,
    name='knowledge_sync_all',
    max_retries=2,
    default_retry_delay=30,
    soft_time_limit=600,
    time_limit=900,
)
def knowledge_sync_all(self: BaseTask) -> dict[str, Any]:
    session = self.get_session()
    try:
        sources = _get_due_sources(session)
        if not sources:
            logger.info('No knowledge sources due for sync')
            return {'synced': 0, 'failed': 0, 'total': 0}

        registry = ProviderRegistry.get_instance()
        now = datetime.now(UTC)
        synced = 0
        failed = 0

        for source in sources:
            try:
                provider = registry.get(source.provider)
                if not provider:
                    _mark_failed(session, source, f'Provider "{source.provider}" not registered', now)
                    failed += 1
                    continue

                results = _run_async(provider.fetch(source.url))
                _ingest_results(session, source.id, results, now)
                _mark_success(session, source, now)
                synced += 1

            except Exception as exc:
                logger.error('Source sync failed', source_id=source.id, error=str(exc))
                _mark_failed(session, source, str(exc), now)
                failed += 1

        logger.info('Knowledge sync completed', synced=synced, failed=failed, total=len(sources))
        return {'synced': synced, 'failed': failed, 'total': len(sources)}

    except Exception as exc:
        session.rollback()
        logger.error('Knowledge sync task failed', error=str(exc))
        raise self.retry(exc=exc) from exc

    finally:
        session.close()


@celery_app.task(
    bind=True,
    base=BaseTask,
    name='knowledge_sync_source',
    max_retries=3,
    default_retry_delay=10,
    soft_time_limit=300,
    time_limit=600,
)
def knowledge_sync_source(self: BaseTask, source_id: str) -> dict[str, Any]:
    session = self.get_session()
    try:
        source_entity = _get_source_by_id(session, source_id)
        if not source_entity:
            raise ValueError(f'Knowledge source {source_id} not found')

        registry = ProviderRegistry.get_instance()
        provider = registry.get(source_entity.provider)
        if not provider:
            raise ValueError(f'Provider "{source_entity.provider}" is not registered')

        now = datetime.now(UTC)
        results = _run_async(provider.fetch(source_entity.url))
        _ingest_results(session, source_entity.id, results, now)
        _mark_success(session, source_entity, now)

        logger.info('Single source sync completed', source_id=source_id, articles=len(results))
        return {'source_id': source_id, 'articles_synced': len(results)}

    except Exception as exc:
        session.rollback()
        logger.error('Single source sync failed', source_id=source_id, error=str(exc))
        raise self.retry(exc=exc) from exc

    finally:
        session.close()


def _run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(asyncio.run, coro)
        return future.result()


def _get_due_sources(session: Session) -> list[KnowledgeSourceEntity]:
    now = datetime.now(UTC)
    conditions = [KnowledgeSourceModel.last_sync_at.is_(None)]
    for interval in SyncInterval:
        if interval == SyncInterval.MANUAL:
            continue
        seconds = SYNC_INTERVAL_MAP.get(interval)
        if seconds is not None:
            threshold = now - timedelta(seconds=seconds)
            conditions.append(KnowledgeSourceModel.last_sync_at < threshold)

    result = session.execute(
        select(KnowledgeSourceModel).where(
            KnowledgeSourceModel.is_active,
            or_(*conditions),
        )
    )
    return [_source_from_model(m) for m in result.scalars().all()]


def _get_source_by_id(session: Session, source_id: str) -> KnowledgeSourceEntity | None:
    result = session.execute(select(KnowledgeSourceModel).where(KnowledgeSourceModel.id == source_id))
    model = result.scalar_one_or_none()
    return _source_from_model(model) if model else None


def _ingest_results(session: Session, source_id: str, results: list[Any], now: datetime) -> None:
    for result in results:
        existing = session.execute(
            select(KnowledgeArticleModel).where(
                KnowledgeArticleModel.source_id == source_id,
                KnowledgeArticleModel.external_id == result.external_id,
            )
        ).scalar_one_or_none()

        checksum = sha256(result.content.encode()).hexdigest()

        if existing:
            if existing.checksum != checksum:
                session.add(
                    KnowledgeVersionModel(
                        id=generate_id(),
                        article_id=existing.id,
                        version=1,
                        content=result.content,
                        checksum=checksum,
                        created_at=now,
                    )
                )
            existing.content = result.content
            existing.checksum = checksum
            existing.updated_at = now
        else:
            session.add(
                KnowledgeArticleModel(
                    id=generate_id(),
                    source_id=source_id,
                    external_id=result.external_id,
                    title=result.title,
                    content=result.content,
                    content_type=result.content_type,
                    url=result.url,
                    author=result.author,
                    summary=result.summary,
                    language=result.language,
                    tags=result.tags,
                    extra_metadata=result.metadata,
                    checksum=checksum,
                    published_at=result.published_at,
                    created_at=now,
                    updated_at=now,
                )
            )

    session.commit()


def _mark_success(session: Session, source: KnowledgeSourceEntity, now: datetime) -> None:
    source.last_sync_at = now
    source.last_sync_status = 'success'
    source.error_message = None
    source.updated_at = now
    session.commit()


def _mark_failed(session: Session, source: KnowledgeSourceEntity, error: str, now: datetime) -> None:
    source.last_sync_at = now
    source.last_sync_status = 'failed'
    source.error_message = error
    source.updated_at = now
    session.commit()


def _source_from_model(model: KnowledgeSourceModel) -> KnowledgeSourceEntity:
    return KnowledgeSourceEntity(
        id=model.id,
        name=model.name,
        source_type=model.source_type,
        url=model.url,
        provider=model.provider,
        is_active=model.is_active,
        sync_interval=model.sync_interval,
        last_sync_at=model.last_sync_at,
        last_sync_status=model.last_sync_status,
        error_message=model.error_message,
        owner_id=model.owner_id,
        config=model.config,
        created_at=model.created_at,
        updated_at=model.updated_at,
    )
