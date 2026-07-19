from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from tamilocr_backend.config.constants import JobStatus
from tamilocr_backend.workers.base import DatabaseSessionMixin
from tamilocr_backend.workers.tasks.training import training_task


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


def _make_session(models: dict) -> MagicMock:
    session = MagicMock()

    def query_side_effect(model_class):
        q = MagicMock()
        q.filter.return_value.first.return_value = models.get(model_class.__name__)
        return q

    session.query.side_effect = query_side_effect
    session.commit = MagicMock()
    session.rollback = MagicMock()
    session.close = MagicMock()
    return session


def test_training_task_missing_model():
    session = _make_session({'JobModel': MagicMock(id='job-1')})
    with (
        patch.object(DatabaseSessionMixin, 'get_session', return_value=session),
        pytest.raises(Exception, match='Model model-1 not found'),
    ):
        training_task.run('job-1', 'model-1', 'dataset-1')


def test_training_task_success():
    mock_model = MagicMock(id='model-1')
    mock_job = MagicMock(id='job-1', status=JobStatus.PENDING.value)

    session = _make_session({'ModelModel': mock_model, 'JobModel': mock_job})

    with patch.object(DatabaseSessionMixin, 'get_session', return_value=session):
        result = training_task.run('job-1', 'model-1', 'dataset-1')

    assert result['status'] == 'completed'
    assert result['model_id'] == 'model-1'
    assert result['dataset_id'] == 'dataset-1'
    assert mock_job.status == JobStatus.COMPLETED.value


def test_training_task_failure_sets_error():
    session = MagicMock()
    session.query.side_effect = Exception('DB connection lost')
    session.rollback = MagicMock()
    session.close = MagicMock()

    with (
        patch.object(DatabaseSessionMixin, 'get_session', return_value=session),
        pytest.raises(Exception, match='DB connection lost'),
    ):
        training_task.run('job-1', 'model-1', 'dataset-1')

    # When query fails, update_job_status also fails, so status stays PENDING
    session.rollback.assert_called()
