from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from tamilocr_backend.application.dataset.service import DatasetService
from tamilocr_backend.config.constants import DatasetStatus
from tamilocr_backend.domain.entities.dataset import DatasetEntity
from tamilocr_backend.shared.exceptions import ConflictError, NotFoundError


@pytest.fixture
def dataset_repo():
    return AsyncMock()


@pytest.fixture
def version_repo():
    return AsyncMock()


@pytest.fixture
def annotation_repo():
    return AsyncMock()


@pytest.fixture
def storage():
    return AsyncMock()


@pytest.fixture
def dataset_service(dataset_repo, version_repo, annotation_repo, storage):
    return DatasetService(
        dataset_repo=dataset_repo,
        version_repo=version_repo,
        annotation_repo=annotation_repo,
        storage=storage,
    )


def _make_dataset(dataset_id: str = 'ds-1', slug: str = 'test-dataset') -> DatasetEntity:
    return DatasetEntity(
        id=dataset_id,
        name='Test Dataset',
        slug=slug,
        description='A test dataset',
        version='0.1.0',
        status=DatasetStatus.DRAFT,
        category='ocr',
        license='MIT',
        language='tam',
        document_types=[],
        total_samples=0,
        total_images=0,
        metadata={},
        tags=[],
        is_public=True,
        owner_id='user-1',
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


@pytest.mark.asyncio
async def test_create_dataset_success(dataset_service, dataset_repo):
    dataset_repo.get_by_slug.return_value = None
    dataset_repo.create.return_value = _make_dataset()

    from tamilocr_backend.application.dataset.schemas import DatasetCreateRequest

    request = DatasetCreateRequest(name='Test Dataset', description='A test dataset', category='ocr', language='tam')
    result = await dataset_service.create_dataset(request, owner_id='user-1')
    assert result.name == 'Test Dataset'
    assert result.slug == 'test-dataset'


@pytest.mark.asyncio
async def test_create_dataset_duplicate_slug(dataset_service, dataset_repo):
    dataset_repo.get_by_slug.return_value = _make_dataset()
    from tamilocr_backend.application.dataset.schemas import DatasetCreateRequest

    request = DatasetCreateRequest(name='test-dataset', description='', category='ocr', language='tam')
    with pytest.raises(ConflictError, match='already exists'):
        await dataset_service.create_dataset(request, owner_id='user-1')


@pytest.mark.asyncio
async def test_get_dataset_found(dataset_service, dataset_repo):
    dataset_repo.get.return_value = _make_dataset()
    result = await dataset_service.get_dataset('ds-1')
    assert result.id == 'ds-1'


@pytest.mark.asyncio
async def test_get_dataset_not_found(dataset_service, dataset_repo):
    dataset_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        await dataset_service.get_dataset('nonexistent')


@pytest.mark.asyncio
async def test_update_dataset(dataset_service, dataset_repo):
    ds = _make_dataset()
    dataset_repo.get.return_value = ds
    dataset_repo.update.return_value = ds

    from tamilocr_backend.application.dataset.schemas import DatasetUpdateRequest

    result = await dataset_service.update_dataset('ds-1', DatasetUpdateRequest(name='Updated Name'))
    assert result.name == 'Updated Name'


@pytest.mark.asyncio
async def test_update_dataset_not_found(dataset_service, dataset_repo):
    dataset_repo.get.return_value = None
    from tamilocr_backend.application.dataset.schemas import DatasetUpdateRequest

    with pytest.raises(NotFoundError):
        await dataset_service.update_dataset('nonexistent', DatasetUpdateRequest(name='X'))


@pytest.mark.asyncio
async def test_list_datasets(dataset_service, dataset_repo):
    dataset_repo.list.return_value = ([_make_dataset(), _make_dataset(dataset_id='ds-2', slug='ds-2')], 2)
    result = await dataset_service.list_datasets()
    assert result.total == 2


@pytest.mark.asyncio
async def test_import_annotation(dataset_service, dataset_repo, annotation_repo, storage):
    ds = _make_dataset()
    dataset_repo.get.return_value = ds
    dataset_repo.update.return_value = ds
    annotation_repo.create.return_value = MagicMock(id='ann-1')
    storage.store.return_value = 'datasets/ds-1/sample-1/img.png'

    result = await dataset_service.import_annotation(
        dataset_id='ds-1',
        image_data=b'fake-image',
        image_filename='img.png',
        text='தமிழ் உரை',
        owner_id='user-1',
    )
    assert result.annotation_id == 'ann-1'
    assert result.dataset_id == 'ds-1'
    assert ds.total_samples == 1


@pytest.mark.asyncio
async def test_import_annotation_dataset_not_found(dataset_service, dataset_repo):
    dataset_repo.get.return_value = None
    with pytest.raises(NotFoundError):
        await dataset_service.import_annotation(
            dataset_id='nonexistent',
            image_data=b'data',
            image_filename='f.png',
            text='text',
            owner_id='user-1',
        )


@pytest.mark.asyncio
async def test_create_version(dataset_service, dataset_repo, version_repo):
    ds = _make_dataset()
    dataset_repo.get.return_value = ds
    dataset_repo.update.return_value = ds
    version_repo.get_by_dataset_and_version.return_value = None
    mock_version = MagicMock()
    mock_version.id = 'ver-1'
    mock_version.dataset_id = 'ds-1'
    mock_version.version = '1.0.0'
    mock_version.change_log = 'Initial release'
    mock_version.total_samples = 0
    mock_version.is_published = False
    mock_version.published_at = None
    mock_version.created_at = datetime.now(UTC)
    version_repo.create.return_value = mock_version

    from tamilocr_backend.application.dataset.schemas import DatasetVersionCreateRequest

    result = await dataset_service.create_version('ds-1', DatasetVersionCreateRequest(version='1.0.0'))
    assert result.version == '1.0.0'


@pytest.mark.asyncio
async def test_create_version_duplicate(dataset_service, dataset_repo, version_repo):
    ds = _make_dataset()
    dataset_repo.get.return_value = ds
    version_repo.get_by_dataset_and_version.return_value = MagicMock()

    from tamilocr_backend.application.dataset.schemas import DatasetVersionCreateRequest

    with pytest.raises(ConflictError, match='already exists'):
        await dataset_service.create_version('ds-1', DatasetVersionCreateRequest(version='0.1.0'))


@pytest.mark.asyncio
async def test_publish_version_success(dataset_service, dataset_repo, version_repo):
    ds = _make_dataset()
    dataset_repo.get.return_value = ds
    mock_version = MagicMock()
    mock_version.is_published = False
    mock_version.id = 'ver-1'
    mock_version.dataset_id = 'ds-1'
    mock_version.version = '1.0.0'
    mock_version.change_log = 'Published version'
    mock_version.total_samples = 0
    mock_version.published_at = None
    mock_version.created_at = datetime.now(UTC)
    version_repo.get_by_dataset_and_version.return_value = mock_version
    version_repo.update.return_value = mock_version

    result = await dataset_service.publish_version('ds-1', '1.0.0')
    assert result.is_published is True


@pytest.mark.asyncio
async def test_publish_version_already_published(dataset_service, dataset_repo, version_repo):
    ds = _make_dataset()
    dataset_repo.get.return_value = ds
    mock_version = MagicMock(is_published=True)
    version_repo.get_by_dataset_and_version.return_value = mock_version

    with pytest.raises(ConflictError, match='already published'):
        await dataset_service.publish_version('ds-1', '1.0.0')
