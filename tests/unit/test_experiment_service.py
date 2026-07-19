from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock

import pytest

from tamilocr_backend.application.experiment.service import ExperimentService
from tamilocr_backend.domain.entities.experiment import ExperimentEntity
from tamilocr_backend.shared.exceptions import ForbiddenError, NotFoundError


@pytest.fixture
def experiment_repo():
    return AsyncMock()


@pytest.fixture
def experiment_service(experiment_repo):
    return ExperimentService(experiment_repo=experiment_repo)


def _make_experiment(exp_id: str = 'exp-1', owner_id: str = 'user-1', status: str = 'proposed') -> ExperimentEntity:
    return ExperimentEntity(
        id=exp_id,
        name='Test Experiment',
        description='Description',
        hypothesis='Hypothesis',
        status=status,
        experiment_type='ocr',
        owner_id=owner_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_create_experiment(experiment_service, experiment_repo):
    experiment_repo.create.return_value = _make_experiment()

    from tamilocr_backend.application.experiment.schemas import ExperimentCreateRequest

    request = ExperimentCreateRequest(name='Test Experiment', experiment_type='ocr')
    result = await experiment_service.create_experiment(request, owner_id='user-1')
    assert result.name == 'Test Experiment'
    assert result.owner_id == 'user-1'


@pytest.mark.asyncio
async def test_get_experiment_found(experiment_service, experiment_repo):
    experiment_repo.get.return_value = _make_experiment()
    result = await experiment_service.get_experiment('exp-1')
    assert result.id == 'exp-1'


@pytest.mark.asyncio
async def test_get_experiment_not_found(experiment_service, experiment_repo):
    experiment_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        await experiment_service.get_experiment('nonexistent')


@pytest.mark.asyncio
async def test_update_experiment_owner(experiment_service, experiment_repo):
    exp = _make_experiment()
    experiment_repo.get.return_value = exp
    experiment_repo.update.return_value = exp

    from tamilocr_backend.application.experiment.schemas import ExperimentUpdateRequest

    result = await experiment_service.update_experiment('exp-1', ExperimentUpdateRequest(name='Updated'), 'user-1')
    assert result.name == 'Updated'


@pytest.mark.asyncio
async def test_update_experiment_not_owner(experiment_service, experiment_repo):
    exp = _make_experiment(owner_id='owner-1')
    experiment_repo.get.return_value = exp

    from tamilocr_backend.application.experiment.schemas import ExperimentUpdateRequest

    with pytest.raises(ForbiddenError, match='Only the owner'):
        await experiment_service.update_experiment('exp-1', ExperimentUpdateRequest(name='X'), 'other-user')


@pytest.mark.asyncio
async def test_update_experiment_not_found(experiment_service, experiment_repo):
    experiment_repo.get.return_value = None
    from tamilocr_backend.application.experiment.schemas import ExperimentUpdateRequest

    with pytest.raises(NotFoundError):
        await experiment_service.update_experiment('nonexistent', ExperimentUpdateRequest(name='X'), 'user-1')


@pytest.mark.asyncio
async def test_delete_experiment_owner(experiment_service, experiment_repo):
    exp = _make_experiment()
    experiment_repo.get.return_value = exp

    await experiment_service.delete_experiment('exp-1', 'user-1')
    assert experiment_repo.delete.called


@pytest.mark.asyncio
async def test_delete_experiment_not_owner(experiment_service, experiment_repo):
    exp = _make_experiment(owner_id='owner-1')
    experiment_repo.get.return_value = exp

    with pytest.raises(ForbiddenError):
        await experiment_service.delete_experiment('exp-1', 'other-user')


@pytest.mark.asyncio
async def test_delete_experiment_not_found(experiment_service, experiment_repo):
    experiment_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        await experiment_service.delete_experiment('nonexistent', 'user-1')


@pytest.mark.asyncio
async def test_list_experiments_by_owner(experiment_service, experiment_repo):
    experiment_repo.list_by_owner.return_value = ([_make_experiment()], 1)
    result = await experiment_service.list_experiments(owner_id='user-1')
    assert result.total == 1


@pytest.mark.asyncio
async def test_list_experiments_by_status(experiment_service, experiment_repo):
    experiment_repo.list_by_status.return_value = ([_make_experiment(status='running')], 1)
    result = await experiment_service.list_experiments(status='running')
    assert result.total == 1


@pytest.mark.asyncio
async def test_list_experiments_all(experiment_service, experiment_repo):
    experiment_repo.list.return_value = ([_make_experiment(), _make_experiment(exp_id='exp-2')], 2)
    result = await experiment_service.list_experiments()
    assert result.total == 2
