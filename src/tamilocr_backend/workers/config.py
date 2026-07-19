from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta

from celery.schedules import schedule

from tamilocr_backend.config.settings import Settings


@dataclass
class CeleryConfig:
    broker_url: str
    result_backend: str
    task_serializer: str = 'json'
    accept_content: list[str] = field(default_factory=lambda: ['json'])
    result_serializer: str = 'json'
    timezone: str = 'UTC'
    enable_utc: bool = True
    task_track_started: bool = True
    task_acks_late: bool = True
    worker_prefetch_multiplier: int = 1
    worker_max_tasks_per_child: int = 1000
    task_soft_time_limit: int = 600
    task_time_limit: int = 900
    task_always_eager: bool = False
    task_eager_produces_forever: bool = False
    beat_schedule: dict | None = None
    task_routes: dict[str, object] = field(
        default_factory=lambda: {
            'tamilocr_backend.workers.tasks.ocr.*': {'queue': 'ocr'},
            'tamilocr_backend.workers.tasks.benchmark.*': {'queue': 'benchmark'},
            'tamilocr_backend.workers.tasks.training.*': {'queue': 'training'},
            'tamilocr_backend.workers.tasks.dataset.*': {'queue': 'dataset'},
            'tamilocr_backend.workers.tasks.knowledge_sync.*': {'queue': 'knowledge'},
            'tamilocr_backend.workers.tasks.analytics_aggregation.*': {'queue': 'analytics'},
        }
    )

    @classmethod
    def from_settings(cls, settings: Settings) -> CeleryConfig:
        return cls(
            broker_url=settings.celery_broker_url,
            result_backend=settings.celery_result_backend_url,
            task_soft_time_limit=settings.celery_task_soft_time_limit,
            task_time_limit=settings.celery_task_time_limit,
            task_always_eager=settings.environment == 'testing' or settings.debug,
            beat_schedule={
                'knowledge_sync_all': {
                    'task': 'knowledge_sync_all',
                    'schedule': schedule(run_every=timedelta(seconds=settings.celery_beat_knowledge_sync_interval)),
                },
                'analytics_aggregate': {
                    'task': 'analytics_aggregate',
                    'schedule': schedule(
                        run_every=timedelta(seconds=settings.celery_beat_analytics_aggregate_interval)
                    ),
                },
            },
        )

    def to_dict(self) -> dict[str, object]:
        from dataclasses import asdict

        data = asdict(self)
        data.pop('broker_url', None)
        data.pop('result_backend', None)
        if data.get('beat_schedule') is None:
            data.pop('beat_schedule', None)
        return data
