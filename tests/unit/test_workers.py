# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from tamilocr_backend.config.constants import JobStatus
from tamilocr_backend.workers.base import DatabaseSessionMixin
from tamilocr_backend.workers.tasks.benchmark import benchmark_task
from tamilocr_backend.workers.tasks.ocr import ocr_task


@pytest.fixture
def mock_job_model():
    job = MagicMock()
    job.id = 'test-job-id'
    job.status = JobStatus.PENDING.value
    job.started_at = None
    job.completed_at = None
    job.error_message = None
    job.result = None
    job.progress = 0.0
    job.progress_message = ''
    return job


@pytest.fixture(autouse=True)
def _heavy_imports():
    import sys

    sys.modules['cv2'] = MagicMock()
    sys.modules['cv2'].IMREAD_COLOR = 1
    sys.modules['pytesseract'] = MagicMock()
    sys.modules['numpy'] = MagicMock()
    sys.modules['numpy'].frombuffer.return_value = b''
    yield


def _make_session(job_model) -> MagicMock:
    session = MagicMock()

    def query_side_effect(model_class):  # noqa: ARG001
        q = MagicMock()
        q.filter.return_value.first.return_value = job_model
        return q

    session.query.side_effect = query_side_effect
    return session


def test_ocr_task_raises_when_job_not_found():
    session = _make_session(None)
    with (
        patch.object(DatabaseSessionMixin, 'get_session', return_value=session),
        pytest.raises(ValueError, match='not found'),
    ):
        ocr_task.run('nonexistent-job', 'base64data', 'tesseract', 'tam', {})


def test_ocr_task_updates_job_on_success(mock_job_model):
    session = _make_session(mock_job_model)
    session.commit = MagicMock()
    ts_mock = __import__('pytesseract')
    cv2_mock = __import__('cv2')
    ts_mock.image_to_string.return_value = 'recognized text'
    cv2_mock.imdecode.return_value = MagicMock()

    with (
        patch.object(DatabaseSessionMixin, 'get_session', return_value=session),
        patch('tamilocr_backend.workers.tasks.ocr.base64.b64decode', return_value=b'data'),
    ):
        result = ocr_task.run('test-job-id', 'dGVzdA==', 'tesseract', 'tam', {})

    assert result['text'] == 'recognized text'
    assert result['engine'] == 'tesseract'
    assert mock_job_model.status == 'completed'


def test_ocr_task_failure_sets_error(mock_job_model):
    session = _make_session(mock_job_model)
    cv2_mock = __import__('cv2')
    cv2_mock.imdecode.side_effect = ValueError('Decode failed')

    with (
        patch.object(DatabaseSessionMixin, 'get_session', return_value=session),
        patch('tamilocr_backend.workers.tasks.ocr.base64.b64decode', return_value=b'data'),
        pytest.raises(ValueError),
    ):
        ocr_task.run('test-job-id', 'bad-base64', 'tesseract', 'tam', {})

    assert mock_job_model.status == JobStatus.FAILED.value
    assert mock_job_model.error_message is not None


def test_benchmark_task_missing_job():
    session = _make_session(None)
    with (
        patch.object(DatabaseSessionMixin, 'get_session', return_value=session),
        pytest.raises(ValueError, match='not found'),
    ):
        benchmark_task.run('nonexistent-job', 'run-1', 'model-1', 'dataset-1', 'tesseract', '5.0')


def test_benchmark_task_creates_result(mock_job_model):
    mock_job_model.status = JobStatus.RUNNING.value
    mock_run_model = MagicMock(id='run-1', status='running')
    mock_model_model = MagicMock(current_version='1.0')
    mock_dataset_model = MagicMock(version='0.1.0')

    query_results = {
        'JobModel': mock_job_model,
        'BenchmarkRunModel': mock_run_model,
        'ModelModel': mock_model_model,
        'DatasetModel': mock_dataset_model,
    }

    session = MagicMock()

    def query_side_effect(model_class):
        q = MagicMock()
        q.filter.return_value.first.return_value = query_results.get(model_class.__name__, mock_job_model)
        return q

    session.query.side_effect = query_side_effect
    session.add = MagicMock()
    session.commit = MagicMock()

    with patch.object(DatabaseSessionMixin, 'get_session', return_value=session):
        result = benchmark_task.run('test-job-id', 'run-1', 'model-1', 'dataset-1', 'tesseract', '5.0')

    assert 'result_id' in result
    assert result['run_id'] == 'run-1'
    assert mock_job_model.status == 'completed'


def test_benchmark_task_failure_sets_error(mock_job_model):
    mock_job_model.status = JobStatus.RUNNING.value
    session = MagicMock()

    def query_side_effect(model_class):
        q = MagicMock()
        # Return mock_job_model for JobModel, None for BenchmarkRunModel (triggers error)
        if model_class.__name__ == 'BenchmarkRunModel':
            q.filter.return_value.first.return_value = None
        else:
            q.filter.return_value.first.return_value = mock_job_model
        return q

    session.query.side_effect = query_side_effect

    with (
        patch.object(DatabaseSessionMixin, 'get_session', return_value=session),
        pytest.raises(Exception),  # noqa: B017
    ):
        benchmark_task.run('test-job-id', 'run-1', 'model-1', 'dataset-1', 'tesseract', '5.0')

    assert mock_job_model.status == JobStatus.FAILED.value
    assert mock_job_model.error_message is not None
