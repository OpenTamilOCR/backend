# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from celery import Celery

from tamilocr_backend.config import Settings
from tamilocr_backend.workers.config import CeleryConfig

settings = Settings()
celery_config = CeleryConfig.from_settings(settings)

celery_app = Celery(
    'tamilocr',
    broker=celery_config.broker_url,
    backend=celery_config.result_backend,
)

celery_app.conf.update(**celery_config.to_dict())

celery_app.autodiscover_tasks(['tamilocr_backend.workers.tasks'])
