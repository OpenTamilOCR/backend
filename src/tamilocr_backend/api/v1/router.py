# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from fastapi import APIRouter

from tamilocr_backend.api.v1.admin import router as admin_router
from tamilocr_backend.api.v1.auth import router as auth_router
from tamilocr_backend.api.v1.benchmarks import router as benchmarks_router
from tamilocr_backend.api.v1.content import router as content_router
from tamilocr_backend.api.v1.datasets import router as datasets_router
from tamilocr_backend.api.v1.experiments import router as experiments_router
from tamilocr_backend.api.v1.health import router as health_router
from tamilocr_backend.api.v1.jobs import router as jobs_router
from tamilocr_backend.api.v1.knowledge import router as knowledge_router
from tamilocr_backend.api.v1.models import router as models_router
from tamilocr_backend.api.v1.ocr import router as ocr_router
from tamilocr_backend.api.v1.organizations import router as organizations_router
from tamilocr_backend.api.v1.training import router as training_router
from tamilocr_backend.api.v1.users import router as users_router

router = APIRouter(prefix='/v1')

router.include_router(health_router)
router.include_router(auth_router)
router.include_router(users_router)
router.include_router(ocr_router)
router.include_router(datasets_router)
router.include_router(models_router)
router.include_router(benchmarks_router)
router.include_router(experiments_router)
router.include_router(training_router)
router.include_router(jobs_router)
router.include_router(admin_router)
router.include_router(organizations_router)
router.include_router(knowledge_router)
router.include_router(content_router)
