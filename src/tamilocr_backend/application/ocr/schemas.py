# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from pydantic import BaseModel, Field


class RecognizeRequest(BaseModel):
    image_base64: str = Field(..., description='Base64-encoded image data')
    engine: str = Field(default='tesseract', max_length=64)
    language: str = Field(default='tam', max_length=16)
    options: dict[str, str] = {}


class RecognizeResponse(BaseModel):
    text: str
    confidence: float
    engine: str
    processing_time_ms: float


class OCRJobRequest(BaseModel):
    image_base64: str = Field(..., description='Base64-encoded image data')
    engine: str = Field(default='tesseract', max_length=64)
    language: str = Field(default='tam', max_length=16)
    options: dict[str, str] = {}


class OCRJobResponse(BaseModel):
    job_id: str
    status: str
