# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from tamilocr_backend.domain.repositories.analytics_repository import AnalyticsEventRepository
from tamilocr_backend.domain.repositories.audit_repository import AuditEntryRepository
from tamilocr_backend.domain.repositories.base import Repository
from tamilocr_backend.domain.repositories.benchmark_repository import (
    BenchmarkResultRepository,
    BenchmarkRunRepository,
)
from tamilocr_backend.domain.repositories.content_repository import (
    ContentCategoryRepository,
    ContentDocumentRepository,
    ContentVersionRepository,
)
from tamilocr_backend.domain.repositories.dataset_repository import (
    AnnotationRepository,
    DatasetRepository,
    DatasetVersionRepository,
)
from tamilocr_backend.domain.repositories.job_repository import JobRepository
from tamilocr_backend.domain.repositories.knowledge_repository import (
    KnowledgeArticleRepository,
    KnowledgeSourceRepository,
    KnowledgeVersionRepository,
)
from tamilocr_backend.domain.repositories.model_repository import (
    ModelRepository,
    ModelVersionRepository,
)
from tamilocr_backend.domain.repositories.organization_repository import (
    MembershipRepository,
    OrganizationRepository,
    TeamRepository,
)
from tamilocr_backend.domain.repositories.user_repository import UserRepository

__all__ = [
    'Repository',
    'UserRepository',
    'OrganizationRepository',
    'TeamRepository',
    'MembershipRepository',
    'AnnotationRepository',
    'DatasetRepository',
    'DatasetVersionRepository',
    'ModelRepository',
    'ModelVersionRepository',
    'BenchmarkRunRepository',
    'BenchmarkResultRepository',
    'JobRepository',
    'KnowledgeSourceRepository',
    'KnowledgeArticleRepository',
    'KnowledgeVersionRepository',
    'ContentDocumentRepository',
    'ContentVersionRepository',
    'ContentCategoryRepository',
    'AnalyticsEventRepository',
    'AuditEntryRepository',
]
