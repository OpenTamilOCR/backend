from __future__ import annotations

import logging as _logging
import os
from datetime import timedelta

from celery import Celery
from celery.schedules import schedule

from tamilocr_backend.infrastructure.logging.setup import setup_logging
from tamilocr_backend.workers.config import CeleryConfig

celery_app = Celery('tamilocr')


def _init_from_env() -> None:
    broker_url = os.environ.get('TAMILOCR_CELERY_BROKER_URL')
    result_backend = os.environ.get('TAMILOCR_CELERY_RESULT_BACKEND_URL')

    if not broker_url or not result_backend:
        return

    config = CeleryConfig(
        broker_url=broker_url,
        result_backend=result_backend,
        beat_schedule={
            'knowledge_sync_all': {
                'task': 'knowledge_sync_all',
                'schedule': schedule(
                    run_every=timedelta(
                        seconds=int(os.environ.get('TAMILOCR_CELERY_BEAT_KNOWLEDGE_SYNC_INTERVAL', '3600'))
                    )
                ),
            },
            'analytics_aggregate': {
                'task': 'analytics_aggregate',
                'schedule': schedule(
                    run_every=timedelta(
                        seconds=int(os.environ.get('TAMILOCR_CELERY_BEAT_ANALYTICS_AGGREGATE_INTERVAL', '86400'))
                    )
                ),
            },
        },
    )

    celery_app.conf.broker_url = broker_url
    celery_app.conf.result_backend = result_backend
    celery_app.conf.update(**config.to_dict())

    celery_app.autodiscover_tasks(['tamilocr_backend.workers.tasks'])

    _setup_worker_logging()


def _setup_worker_logging() -> None:
    from tamilocr_backend.config.settings import Settings

    try:
        settings = Settings()
        setup_logging(settings)
        celery_app.conf.worker_hijack_root_logger = False
    except Exception as exc:
        _logging.warning('Worker logging setup failed: %s', exc)


def configure_celery(
    *,
    broker_url: str | None = None,
    result_backend: str | None = None,
    **kwargs: object,
) -> None:
    from tamilocr_backend.config import Settings

    settings = Settings()
    config = CeleryConfig.from_settings(settings)

    celery_app.conf.broker_url = broker_url or config.broker_url
    celery_app.conf.result_backend = result_backend or config.result_backend
    celery_app.conf.update(**config.to_dict())
    celery_app.conf.update(**kwargs)

    celery_app.autodiscover_tasks(['tamilocr_backend.workers.tasks'])


_init_from_env()
