# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from dataclasses import dataclass, field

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
    task_soft_time_limit: int = 600
    task_time_limit: int = 900
    task_always_eager: bool = False
    task_eager_produces_forever: bool = False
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
            task_always_eager=settings.environment == 'testing' or settings.debug,
        )

    def to_dict(self) -> dict[str, object]:
        from dataclasses import asdict

        data = asdict(self)
        # broker_url and result_backend are already set via the Celery() constructor
        data.pop('broker_url', None)
        data.pop('result_backend', None)
        return data
