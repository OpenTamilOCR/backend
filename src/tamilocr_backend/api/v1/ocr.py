# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from tamilocr_backend.api.dependencies import get_current_user, get_ocr_service
from tamilocr_backend.application.ocr.schemas import (
    OCRJobRequest,
    OCRJobResponse,
    RecognizeRequest,
    RecognizeResponse,
)
from tamilocr_backend.application.ocr.service import OCRService
from tamilocr_backend.domain.entities.user import UserEntity

router = APIRouter(prefix='/ocr', tags=['ocr'])


@router.post(
    '/recognize',
    response_model=RecognizeResponse,
    description='Perform synchronous OCR recognition on a base64-encoded image.',
)
async def recognize_text(
    request: RecognizeRequest,
    ocr_service: OCRService = Depends(get_ocr_service),
) -> RecognizeResponse:
    return await ocr_service.recognize(request)


@router.post(
    '/jobs',
    response_model=OCRJobResponse,
    status_code=status.HTTP_201_CREATED,
    description='Submit an image for async OCR processing via Celery worker.',
)
async def create_ocr_job(
    request: OCRJobRequest,
    current_user: UserEntity = Depends(get_current_user),
    ocr_service: OCRService = Depends(get_ocr_service),
) -> OCRJobResponse:
    return await ocr_service.create_ocr_job(request, owner_id=current_user.id)
