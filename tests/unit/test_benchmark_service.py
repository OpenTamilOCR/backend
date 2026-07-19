from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tamilocr_backend.application.benchmark.service import BenchmarkService
from tamilocr_backend.domain.entities.benchmark import BenchmarkRunEntity
from tamilocr_backend.shared.exceptions import NotFoundError


@pytest.fixture
def run_repo():
    return AsyncMock()


@pytest.fixture
def result_repo():
    return AsyncMock()


@pytest.fixture
def job_repo():
    return AsyncMock()


@pytest.fixture
def benchmark_service(run_repo, result_repo, job_repo):
    return BenchmarkService(run_repo=run_repo, result_repo=result_repo, job_repo=job_repo)


def _make_run(run_id: str = 'run-1') -> BenchmarkRunEntity:
    now = datetime.now(UTC)
    return BenchmarkRunEntity(
        id=run_id,
        model_id='model-1',
        model_version='1.0',
        dataset_id='dataset-1',
        dataset_version='0.1',
        engine='tesseract',
        engine_version='5.0',
        status='pending',
        started_at=now,
        created_at=now,
    )


@pytest.mark.asyncio
async def test_list_results(benchmark_service, result_repo):
    result_repo.list.return_value = ([], 0)
    result = await benchmark_service.list_results()
    assert result.total == 0


@pytest.mark.asyncio
async def test_get_run_found(benchmark_service, run_repo):
    run_repo.get.return_value = _make_run()
    result = await benchmark_service.get_run('run-1')
    assert result.id == 'run-1'


@pytest.mark.asyncio
async def test_get_run_not_found(benchmark_service, run_repo):
    run_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        await benchmark_service.get_run('nonexistent')


@pytest.mark.asyncio
async def test_get_leaderboard(benchmark_service, result_repo):
    result_repo.get_leaderboard.return_value = []
    result = await benchmark_service.get_leaderboard(dataset_id='dataset-1', metric='cer')
    assert result == []


@pytest.mark.asyncio
async def test_create_run_dispatches_task(benchmark_service, run_repo, job_repo):
    run_repo.create.return_value = _make_run()
    job_repo.create.return_value = MagicMock(id='job-1')

    with patch('tamilocr_backend.workers.tasks.benchmark.benchmark_task') as mock_task:
        result = await benchmark_service.create_run(
            model_id='model-1',
            model_version='1.0',
            dataset_id='dataset-1',
            dataset_version='0.1',
            engine='tesseract',
            engine_version='5.0',
            owner_id='user-1',
        )
        assert result.id == 'run-1'
        mock_task.delay.assert_called_once()
