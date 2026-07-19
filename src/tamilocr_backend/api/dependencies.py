# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import cast

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tamilocr_backend.application.auth.service import AuthService
from tamilocr_backend.application.benchmark.service import BenchmarkService
from tamilocr_backend.application.content.service import ContentManagementService
from tamilocr_backend.application.dataset.service import DatasetService
from tamilocr_backend.application.experiment.service import ExperimentService
from tamilocr_backend.application.job.service import JobService
from tamilocr_backend.application.knowledge.service import KnowledgeService
from tamilocr_backend.application.model.service import ModelService
from tamilocr_backend.application.ocr.service import OCRService
from tamilocr_backend.application.organization.service import OrganizationService
from tamilocr_backend.application.user.service import UserService
from tamilocr_backend.config import Settings, get_settings
from tamilocr_backend.config.constants import Role
from tamilocr_backend.config.constants import StorageBackend as StorageBackendEnum
from tamilocr_backend.domain.entities.user import UserEntity
from tamilocr_backend.domain.services.authorization import AuthorizationService
from tamilocr_backend.domain.services.event_bus import EventBus
from tamilocr_backend.domain.services.search import SearchBackend
from tamilocr_backend.infrastructure.authorization import SQLAuthorizationService
from tamilocr_backend.infrastructure.database.session import session_makers
from tamilocr_backend.infrastructure.repositories.audit_repository import SQLAuditEntryRepository
from tamilocr_backend.infrastructure.repositories.benchmark_repository import (
    SQLBenchmarkResultRepository,
    SQLBenchmarkRunRepository,
)
from tamilocr_backend.infrastructure.repositories.content_repository import (
    SQLContentCategoryRepository,
    SQLContentDocumentRepository,
    SQLContentVersionRepository,
)
from tamilocr_backend.infrastructure.repositories.dataset_repository import (
    SQLAnnotationRepository,
    SQLDatasetRepository,
    SQLDatasetVersionRepository,
)
from tamilocr_backend.infrastructure.repositories.experiment_repository import (
    SQLExperimentRepository,
)
from tamilocr_backend.infrastructure.repositories.job_repository import SQLJobRepository
from tamilocr_backend.infrastructure.repositories.knowledge_repository import (
    SQLKnowledgeArticleRepository,
    SQLKnowledgeSourceRepository,
    SQLKnowledgeVersionRepository,
)
from tamilocr_backend.infrastructure.repositories.model_repository import (
    SQLModelRepository,
    SQLModelVersionRepository,
)
from tamilocr_backend.infrastructure.repositories.organization_repository import (
    SQLMembershipRepository,
    SQLOrganizationRepository,
    SQLTeamRepository,
)
from tamilocr_backend.infrastructure.repositories.user_repository import SQLUserRepository
from tamilocr_backend.infrastructure.search import create_search_backend
from tamilocr_backend.infrastructure.storage import LocalStorage, S3Storage, StorageBackend
from tamilocr_backend.security.jwt import decode_token
from tamilocr_backend.shared.exceptions import AuthenticationError, ForbiddenError

_security_scheme = HTTPBearer(auto_error=False)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    maker = cast(async_sessionmaker[AsyncSession] | None, session_makers.get('default'))
    if maker is None:
        raise RuntimeError('Database not initialized')
    session = maker()
    try:
        yield session
        await session.commit()
    except Exception:
        if session.in_transaction():
            await session.rollback()
        raise
    finally:
        await session.close()


async def get_user_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLUserRepository:
    return SQLUserRepository(session)


async def get_dataset_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLDatasetRepository:
    return SQLDatasetRepository(session)


async def get_dataset_version_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLDatasetVersionRepository:
    return SQLDatasetVersionRepository(session)


async def get_model_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLModelRepository:
    return SQLModelRepository(session)


async def get_model_version_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLModelVersionRepository:
    return SQLModelVersionRepository(session)


async def get_benchmark_run_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLBenchmarkRunRepository:
    return SQLBenchmarkRunRepository(session)


async def get_benchmark_result_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLBenchmarkResultRepository:
    return SQLBenchmarkResultRepository(session)


async def get_job_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLJobRepository:
    return SQLJobRepository(session)


async def get_experiment_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLExperimentRepository:
    return SQLExperimentRepository(session)


async def get_auth_service(
    user_repo: SQLUserRepository = Depends(get_user_repo),
    settings: Settings = Depends(get_settings),
) -> AuthService:
    cache = None
    try:
        from tamilocr_backend.infrastructure.cache.redis import get_redis_cache

        cache = await get_redis_cache()
    except RuntimeError:
        pass  # Redis not initialized (e.g., in testing)
    return AuthService(user_repo=user_repo, settings=settings, cache=cache)


async def get_user_service(
    user_repo: SQLUserRepository = Depends(get_user_repo),
) -> UserService:
    return UserService(user_repo=user_repo)


async def get_annotation_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLAnnotationRepository:
    return SQLAnnotationRepository(session)


def get_storage_backend(settings: Settings = Depends(get_settings)) -> StorageBackend:
    if settings.storage_backend == StorageBackendEnum.LOCAL:
        return LocalStorage(settings.storage_local_path_resolved)
    return S3Storage(
        endpoint_url=settings.storage_s3_endpoint_url,
        access_key_id=settings.storage_s3_access_key_id,
        secret_access_key=settings.storage_s3_secret_access_key,
        region=settings.storage_s3_region,
        bucket=settings.storage_s3_bucket,
    )


async def get_dataset_service(
    dataset_repo: SQLDatasetRepository = Depends(get_dataset_repo),
    version_repo: SQLDatasetVersionRepository = Depends(get_dataset_version_repo),
    annotation_repo: SQLAnnotationRepository = Depends(get_annotation_repo),
    storage: StorageBackend = Depends(get_storage_backend),
) -> DatasetService:
    return DatasetService(
        dataset_repo=dataset_repo,
        version_repo=version_repo,
        annotation_repo=annotation_repo,
        storage=storage,
    )


async def get_model_service(
    model_repo: SQLModelRepository = Depends(get_model_repo),
    version_repo: SQLModelVersionRepository = Depends(get_model_version_repo),
) -> ModelService:
    return ModelService(model_repo=model_repo, version_repo=version_repo)


async def get_benchmark_service(
    run_repo: SQLBenchmarkRunRepository = Depends(get_benchmark_run_repo),
    result_repo: SQLBenchmarkResultRepository = Depends(get_benchmark_result_repo),
    job_repo: SQLJobRepository = Depends(get_job_repo),
) -> BenchmarkService:
    return BenchmarkService(run_repo=run_repo, result_repo=result_repo, job_repo=job_repo)


async def get_job_service(
    job_repo: SQLJobRepository = Depends(get_job_repo),
) -> JobService:
    return JobService(job_repo=job_repo)


async def get_ocr_service(
    job_repo: SQLJobRepository = Depends(get_job_repo),
) -> OCRService:
    return OCRService(job_repo=job_repo)


async def get_experiment_service(
    experiment_repo: SQLExperimentRepository = Depends(get_experiment_repo),
) -> ExperimentService:
    return ExperimentService(experiment_repo=experiment_repo)


# Platform Module DI providers


async def get_org_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLOrganizationRepository:
    return SQLOrganizationRepository(session)


async def get_team_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLTeamRepository:
    return SQLTeamRepository(session)


async def get_membership_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLMembershipRepository:
    return SQLMembershipRepository(session)


async def get_organization_service(
    org_repo: SQLOrganizationRepository = Depends(get_org_repo),
    team_repo: SQLTeamRepository = Depends(get_team_repo),
    membership_repo: SQLMembershipRepository = Depends(get_membership_repo),
) -> OrganizationService:
    return OrganizationService(org_repo=org_repo, team_repo=team_repo, membership_repo=membership_repo)


async def get_knowledge_source_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLKnowledgeSourceRepository:
    return SQLKnowledgeSourceRepository(session)


async def get_knowledge_article_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLKnowledgeArticleRepository:
    return SQLKnowledgeArticleRepository(session)


async def get_knowledge_version_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLKnowledgeVersionRepository:
    return SQLKnowledgeVersionRepository(session)


async def get_knowledge_service(
    source_repo: SQLKnowledgeSourceRepository = Depends(get_knowledge_source_repo),
    article_repo: SQLKnowledgeArticleRepository = Depends(get_knowledge_article_repo),
    version_repo: SQLKnowledgeVersionRepository = Depends(get_knowledge_version_repo),
) -> KnowledgeService:
    return KnowledgeService(source_repo=source_repo, article_repo=article_repo, version_repo=version_repo)


async def get_content_doc_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLContentDocumentRepository:
    return SQLContentDocumentRepository(session)


async def get_content_version_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLContentVersionRepository:
    return SQLContentVersionRepository(session)


async def get_content_category_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLContentCategoryRepository:
    return SQLContentCategoryRepository(session)


async def get_content_service(
    document_repo: SQLContentDocumentRepository = Depends(get_content_doc_repo),
    version_repo: SQLContentVersionRepository = Depends(get_content_version_repo),
    category_repo: SQLContentCategoryRepository = Depends(get_content_category_repo),
) -> ContentManagementService:
    return ContentManagementService(document_repo=document_repo, version_repo=version_repo, category_repo=category_repo)


async def get_audit_repo(
    session: AsyncSession = Depends(get_db_session),
) -> SQLAuditEntryRepository:
    return SQLAuditEntryRepository(session)


async def get_search_backend(
    session: AsyncSession = Depends(get_db_session),
) -> SearchBackend:
    return create_search_backend(session, settings=get_settings())


def get_event_bus() -> EventBus:
    from tamilocr_backend.infrastructure.event_bus import get_default_bus

    return get_default_bus()


async def get_authorization_service(
    membership_repo: SQLMembershipRepository = Depends(get_membership_repo),
) -> AuthorizationService:
    return SQLAuthorizationService(membership_repo=membership_repo)


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_security_scheme),
    settings: Settings = Depends(get_settings),
    session: AsyncSession = Depends(get_db_session),
) -> UserEntity:
    if credentials is None:
        token = request.headers.get('Authorization', '').removeprefix('Bearer ').strip()
        if not token:
            raise AuthenticationError(message='Missing authentication token')
    else:
        token = credentials.credentials

    try:
        claims = decode_token(token, settings)
    except Exception as e:
        raise AuthenticationError(message='Invalid or expired token') from e

    repo = SQLUserRepository(session)
    user = await repo.get(claims.sub)
    if user is None:
        raise AuthenticationError(message='User not found')
    if not user.is_active:
        raise AuthenticationError(message='Account is deactivated')

    return user


async def get_current_admin_user(
    current_user: UserEntity = Depends(get_current_user),
) -> UserEntity:
    if current_user.role != Role.ADMIN:
        raise ForbiddenError(message='Admin privileges required')
    return current_user
