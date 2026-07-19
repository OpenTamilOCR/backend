from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

import pytest

from tamilocr_backend.application.ocr.service import OCRService
from tamilocr_backend.config.constants import JobStatus, JobType
from tamilocr_backend.domain.entities.job import JobEntity
from tamilocr_backend.shared.exceptions import ServiceUnavailableError


@pytest.fixture
def job_repo():
    return AsyncMock()


@pytest.fixture
def ocr_service(job_repo):
    return OCRService(job_repo=job_repo)


@pytest.mark.asyncio
async def test_create_ocr_job(ocr_service, job_repo):
    job_repo.create.return_value = JobEntity(
        id='job-1',
        job_type=JobType.OCR,
        status=JobStatus.PENDING,
        payload={},
        owner_id='user-1',
        priority=0,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )

    with patch('tamilocr_backend.workers.tasks.ocr.ocr_task') as mock_task:
        from tamilocr_backend.application.ocr.schemas import OCRJobRequest

        request = OCRJobRequest(image_base64='dGVzdA==', engine='tesseract', language='tam')
        result = await ocr_service.create_ocr_job(request, owner_id='user-1')

        assert result.job_id == 'job-1'
        assert result.status == 'pending'
        mock_task.delay.assert_called_once()


@pytest.mark.asyncio
async def test_create_ocr_job_dispatch_failure(ocr_service, job_repo):
    job_repo.create.return_value = JobEntity(
        id='job-2',
        job_type=JobType.OCR,
        status=JobStatus.PENDING,
        payload={},
        owner_id='user-1',
        priority=0,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )

    with patch('tamilocr_backend.workers.tasks.ocr.ocr_task') as mock_task:
        mock_task.delay.side_effect = Exception('Broker unavailable')
        from tamilocr_backend.application.ocr.schemas import OCRJobRequest

        request = OCRJobRequest(image_base64='dGVzdA==', engine='tesseract', language='tam')
        result = await ocr_service.create_ocr_job(request, owner_id='user-1')

        assert result.job_id == 'job-2'
        assert result.status == 'pending'


@pytest.mark.asyncio
async def test_recognize_import_error(ocr_service):
    with patch.dict('sys.modules', {'cv2': None}):
        from tamilocr_backend.application.ocr.schemas import RecognizeRequest

        request = RecognizeRequest(image_base64='dGVzdA==', engine='tesseract')
        with pytest.raises(ServiceUnavailableError, match='OCR engine is not available'):
            await ocr_service.recognize(request)
