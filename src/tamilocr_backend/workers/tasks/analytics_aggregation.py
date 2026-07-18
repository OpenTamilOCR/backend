# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from tamilocr_backend.config.constants import AnalyticsEventType
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.workers.base import BaseTask
from tamilocr_backend.workers.celery_app import celery_app

logger = get_logger(__name__)

RETENTION_DAYS = 90


@celery_app.task(
    bind=True,
    base=BaseTask,
    name='analytics_aggregate',
    max_retries=2,
    default_retry_delay=30,
    soft_time_limit=300,
    time_limit=600,
)
def analytics_aggregate(self: BaseTask) -> dict[str, Any]:
    session = self.get_session()
    try:
        now = datetime.now(UTC)
        cutoff = now - timedelta(days=RETENTION_DAYS)

        from sqlalchemy import func

        from tamilocr_backend.infrastructure.database.models.analytics import AnalyticsEventModel

        total_before = session.query(func.count(AnalyticsEventModel.id)).scalar() or 0

        old = session.query(AnalyticsEventModel).filter(AnalyticsEventModel.created_at < cutoff).all()
        pruned = len(old)
        for record in old:
            session.delete(record)

        if pruned:
            session.commit()
            logger.info(
                'Analytics retention pruned',
                pruned=pruned,
                retention_days=RETENTION_DAYS,
            )

        total_after = session.query(func.count(AnalyticsEventModel.id)).scalar() or 0

        event_counts: dict[str, int] = {}
        for event_type in AnalyticsEventType:
            count = (
                session.query(func.count(AnalyticsEventModel.id))
                .filter(
                    AnalyticsEventModel.event_type == event_type.value,
                    AnalyticsEventModel.created_at >= now - timedelta(days=1),
                )
                .scalar()
                or 0
            )
            if count > 0:
                event_counts[event_type.value] = count

        logger.info(
            'Analytics aggregation completed',
            total_before=total_before,
            total_after=total_after,
            pruned=pruned,
            daily_counts=event_counts,
        )
        return {
            'total_before': total_before,
            'total_after': total_after,
            'pruned': pruned,
            'daily_counts': event_counts,
        }

    except Exception as exc:
        session.rollback()
        logger.error('Analytics aggregation failed', error=str(exc))
        raise self.retry(exc=exc) from exc

    finally:
        session.close()
