# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from tamilocr_backend.application.ocr.schemas import (
    OCRJobRequest,
    OCRJobResponse,
    RecognizeRequest,
    RecognizeResponse,
)
from tamilocr_backend.config.constants import JobStatus, JobType
from tamilocr_backend.domain.entities.job import JobEntity
from tamilocr_backend.domain.repositories.job_repository import JobRepository
from tamilocr_backend.infrastructure.logging.setup import get_logger
from tamilocr_backend.shared.exceptions import ServiceUnavailableError, ValidationError
from tamilocr_backend.shared.utils import generate_id

logger = get_logger(__name__)


class OCRService:
    def __init__(self, job_repo: JobRepository) -> None:
        self._job_repo = job_repo

    async def recognize(self, request: RecognizeRequest) -> RecognizeResponse:
        try:
            import base64

            import cv2
            import numpy as np

            image_data = base64.b64decode(request.image_base64)
            nparr = np.frombuffer(image_data, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is None:
                raise ValidationError(message='Could not decode image from base64 data')

            import pytesseract

            config = ' '.join(f'{k}={v}' for k, v in request.options.items())
            lang = request.language
            text = pytesseract.image_to_string(img, lang=lang, config=config)
            confidence = 0.0

            return RecognizeResponse(
                text=text.strip(),
                confidence=confidence,
                engine=request.engine,
                processing_time_ms=0.0,
            )
        except ImportError:
            raise ServiceUnavailableError(message='OCR engine is not available') from None
        except Exception as e:
            raise ValidationError(message=str(e)) from e

    async def create_ocr_job(self, request: OCRJobRequest, owner_id: str | None) -> OCRJobResponse:
        from datetime import UTC, datetime

        job = JobEntity(
            id=generate_id(),
            job_type=JobType.OCR,
            status=JobStatus.PENDING,
            payload=request.model_dump(),
            owner_id=owner_id,
            priority=0,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )
        created = await self._job_repo.create(job)
        logger.info('OCR job created', job_id=created.id)

        try:
            from tamilocr_backend.workers.tasks.ocr import ocr_task

            ocr_task.delay(
                job_id=created.id,
                image_base64=request.image_base64,
                engine=request.engine,
                language=request.language,
                options=request.options,
            )
        except Exception:
            logger.warning('Failed to dispatch OCR task', job_id=created.id)

        return OCRJobResponse(job_id=created.id, status=created.status.value)
