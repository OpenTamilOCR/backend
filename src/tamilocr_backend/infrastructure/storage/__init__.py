# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from tamilocr_backend.config import Settings
from tamilocr_backend.config.constants import StorageBackend as StorageBackendEnum
from tamilocr_backend.infrastructure.storage.base import StorageBackend, StorageError
from tamilocr_backend.infrastructure.storage.local import LocalStorage
from tamilocr_backend.infrastructure.storage.s3 import S3Storage

__all__ = ['StorageBackend', 'StorageError', 'LocalStorage', 'S3Storage', 'create_storage_backend']


def create_storage_backend(settings: Settings) -> StorageBackend:
    if settings.storage_backend == StorageBackendEnum.LOCAL:
        return LocalStorage(settings.storage_local_path_resolved)
    if settings.storage_backend == StorageBackendEnum.S3:
        return S3Storage(
            endpoint_url=settings.storage_s3_endpoint_url,
            access_key_id=settings.storage_s3_access_key_id,
            secret_access_key=settings.storage_s3_secret_access_key,
            region=settings.storage_s3_region,
            bucket=settings.storage_s3_bucket,
        )
    msg = f'Unsupported storage backend: {settings.storage_backend!r}. Supported: local, s3'
    raise ValueError(msg)
