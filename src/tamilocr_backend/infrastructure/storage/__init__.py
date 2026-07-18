# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from tamilocr_backend.infrastructure.storage.base import StorageBackend, StorageError
from tamilocr_backend.infrastructure.storage.local import LocalStorage
from tamilocr_backend.infrastructure.storage.s3 import S3Storage

__all__ = ['StorageBackend', 'StorageError', 'LocalStorage', 'S3Storage']
