from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from tamilocr_backend.application.job.service import JobService
from tamilocr_backend.config.constants import JobStatus, JobType
from tamilocr_backend.domain.entities.job import JobEntity
from tamilocr_backend.shared.exceptions import NotFoundError


@pytest.fixture
def job_repo():
    return AsyncMock()


@pytest.fixture
def job_service(job_repo):
    return JobService(job_repo=job_repo)


def _make_job(job_id: str = 'job-1') -> JobEntity:
    return JobEntity(
        id=job_id,
        job_type=JobType.OCR,
        status=JobStatus.PENDING,
        payload={},
        owner_id='user-1',
        priority=0,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_get_job_found(job_service, job_repo):
    job_repo.get.return_value = _make_job()
    result = await job_service.get_job('job-1')
    assert result.id == 'job-1'


@pytest.mark.asyncio
async def test_get_job_not_found(job_service, job_repo):
    job_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        await job_service.get_job('nonexistent')


@pytest.mark.asyncio
async def test_list_jobs(job_service, job_repo):
    job_repo.list.return_value = ([_make_job(), _make_job(job_id='job-2')], 2)
    result = await job_service.list_jobs()
    assert result.total == 2


@pytest.mark.asyncio
async def test_list_jobs_empty(job_service, job_repo):
    job_repo.list.return_value = ([], 0)
    result = await job_service.list_jobs()
    assert result.total == 0


@pytest.mark.asyncio
async def test_create_job(job_service, job_repo):
    job_repo.create.return_value = _make_job()
    result = await job_service.create_job(job_type='ocr', status='pending', owner_id='user-1')
    assert result.job_type == 'ocr'
