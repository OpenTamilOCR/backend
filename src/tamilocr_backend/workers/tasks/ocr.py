# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import base64

from numpy import frombuffer, uint8

from tamilocr_backend.config.constants import JobStatus
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.workers.base import BaseTask
from tamilocr_backend.workers.celery_app import celery_app

logger = get_logger(__name__)


@celery_app.task(
    bind=True,
    base=BaseTask,
    name='process_ocr',
    max_retries=3,
    default_retry_delay=5,
)
def ocr_task(
    self: BaseTask,
    job_id: str,
    image_base64: str,
    engine: str = 'tesseract',
    language: str = 'tam',
    options: dict[str, str] | None = None,
) -> dict[str, object]:
    options = options or {}
    session = self.get_session()
    try:
        if not self._verify_job_exists(session, job_id):
            raise ValueError(f'Job {job_id} not found')

        self.update_job_status(session, job_id, JobStatus.RUNNING)

        import cv2  # noqa: F401
        import pytesseract

        image_data = base64.b64decode(image_base64)
        nparr = frombuffer(image_data, uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError('Could not decode image from base64 data')

        config = ' '.join(f'{k}={v}' for k, v in options.items())
        text = pytesseract.image_to_string(img, lang=language, config=config)
        result: dict[str, object] = {
            'text': text.strip(),
            'engine': engine,
            'language': language,
        }

        self.update_job_status(
            session,
            job_id,
            JobStatus.COMPLETED,
            result=result,
            progress=100.0,
            progress_message='OCR completed',
        )

        logger.info('OCR task completed', job_id=job_id)
        return result

    except Exception as exc:
        session.rollback()
        self.update_job_status(session, job_id, JobStatus.FAILED, error_message=str(exc))
        logger.error('OCR task failed', job_id=job_id, error=str(exc))
        raise self.retry(exc=exc) from exc

    finally:
        session.close()
