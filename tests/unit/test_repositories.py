# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from tamilocr_backend.config.constants import Role
from tamilocr_backend.domain.entities.experiment import ExperimentEntity
from tamilocr_backend.domain.entities.user import UserEntity
from tamilocr_backend.infrastructure.repositories.experiment_repository import (
    SQLExperimentRepository,
)
from tamilocr_backend.infrastructure.repositories.user_repository import SQLUserRepository
from tamilocr_backend.security.password import hash_password


@pytest.mark.asyncio
async def test_user_repository_create(db_session):
    repo = SQLUserRepository(db_session)
    user = UserEntity(
        username='create_test',
        email='create@test.com',
        hashed_password=hash_password('TestPass123!'),
        role=Role.USER,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    created = await repo.create(user)
    assert created.id is not None
    assert created.username == 'create_test'

    fetched = await repo.get(created.id)
    assert fetched is not None
    assert fetched.email == 'create@test.com'

    await db_session.commit()


@pytest.mark.asyncio
async def test_user_repository_get_by_username(db_session):
    repo = SQLUserRepository(db_session)
    user = UserEntity(
        username='unique_user',
        email='unique@test.com',
        hashed_password=hash_password('TestPass123!'),
        role=Role.USER,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    await repo.create(user)
    await db_session.commit()

    fetched = await repo.get_by_username('unique_user')
    assert fetched is not None
    assert fetched.email == 'unique@test.com'

    not_found = await repo.get_by_username('nonexistent')
    assert not_found is None


@pytest.mark.asyncio
async def test_user_repository_get_by_email(db_session):
    repo = SQLUserRepository(db_session)
    user = UserEntity(
        username='email_test',
        email='findme@test.com',
        hashed_password=hash_password('TestPass123!'),
        role=Role.USER,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    await repo.create(user)
    await db_session.commit()

    fetched = await repo.get_by_email('findme@test.com')
    assert fetched is not None
    assert fetched.username == 'email_test'


@pytest.mark.asyncio
async def test_user_repository_delete(db_session):
    repo = SQLUserRepository(db_session)
    user = UserEntity(
        username='delete_test',
        email='delete@test.com',
        hashed_password=hash_password('TestPass123!'),
        role=Role.USER,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    created = await repo.create(user)
    await db_session.commit()

    await repo.delete(created.id)
    await db_session.commit()

    fetched = await repo.get(created.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_experiment_repository_create(db_session):
    repo = SQLExperimentRepository(db_session)
    now = datetime.now(UTC)
    exp = ExperimentEntity(
        name='test-experiment',
        description='A test experiment',
        hypothesis='',
        experiment_type='ocr',
        status='proposed',
        created_at=now,
        updated_at=now,
    )
    created = await repo.create(exp)
    assert created.id is not None
    assert created.name == 'test-experiment'
    assert created.status == 'proposed'

    fetched = await repo.get(created.id)
    assert fetched is not None
    assert fetched.experiment_type == 'ocr'
    await db_session.commit()


@pytest.mark.asyncio
async def test_experiment_repository_update(db_session):
    repo = SQLExperimentRepository(db_session)
    now = datetime.now(UTC)
    exp = await repo.create(
        ExperimentEntity(
            name='before-update',
            description='',
            hypothesis='',
            experiment_type='benchmark',
            created_at=now,
            updated_at=now,
        )
    )
    await db_session.commit()

    exp.name = 'after-update'
    exp.status = 'running'
    updated = await repo.update(exp)
    await db_session.commit()

    assert updated.name == 'after-update'
    assert updated.status == 'running'

    fetched = await repo.get(exp.id)
    assert fetched is not None
    assert fetched.name == 'after-update'


@pytest.mark.asyncio
async def test_experiment_repository_delete(db_session):
    repo = SQLExperimentRepository(db_session)
    now = datetime.now(UTC)
    exp = await repo.create(
        ExperimentEntity(
            name='to-delete',
            description='',
            hypothesis='',
            experiment_type='ocr',
            created_at=now,
            updated_at=now,
        )
    )
    await db_session.commit()

    await repo.delete(exp.id)
    await db_session.commit()

    fetched = await repo.get(exp.id)
    assert fetched is None


@pytest.mark.asyncio
async def test_experiment_repository_list_by_owner(db_session):
    repo = SQLExperimentRepository(db_session)
    now = datetime.now(UTC)
    owner_a = 'owner-a'
    owner_b = 'owner-b'

    for i in range(3):
        await repo.create(
            ExperimentEntity(
                name=f'a-{i}',
                description='',
                hypothesis='',
                experiment_type='ocr',
                owner_id=owner_a,
                created_at=now,
                updated_at=now,
            )
        )
    for i in range(2):
        await repo.create(
            ExperimentEntity(
                name=f'b-{i}',
                description='',
                hypothesis='',
                experiment_type='ocr',
                owner_id=owner_b,
                created_at=now,
                updated_at=now,
            )
        )
    await db_session.commit()

    items_a, total_a = await repo.list_by_owner(owner_a)
    assert total_a == 3
    assert len(items_a) == 3

    items_b, total_b = await repo.list_by_owner(owner_b)
    assert total_b == 2

    items_empty, total_empty = await repo.list_by_owner('nonexistent')
    assert total_empty == 0


@pytest.mark.asyncio
async def test_experiment_repository_list_by_status(db_session):
    repo = SQLExperimentRepository(db_session)
    now = datetime.now(UTC)

    for s in ['proposed', 'running', 'completed']:
        await repo.create(
            ExperimentEntity(
                name=f'exp-{s}',
                description='',
                hypothesis='',
                experiment_type='ocr',
                status=s,
                created_at=now,
                updated_at=now,
            )
        )
    await db_session.commit()

    items, total = await repo.list_by_status('running')
    assert total == 1
    assert items[0].status == 'running'

    items_all, total_all = await repo.list()
    assert total_all == 3
