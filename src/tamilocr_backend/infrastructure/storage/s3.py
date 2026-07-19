# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import asyncio
import builtins
from functools import partial

import boto3
from botocore.exceptions import ClientError

from tamilocr_backend.infrastructure.storage.base import StorageBackend, StorageError


class S3Storage(StorageBackend):
    def __init__(
        self,
        bucket: str,
        endpoint_url: str | None = None,
        access_key_id: str | None = None,
        secret_access_key: str | None = None,
        region: str = 'us-east-1',
    ) -> None:
        self.bucket = bucket
        session = boto3.Session(
            aws_access_key_id=access_key_id,
            aws_secret_access_key=secret_access_key,
            region_name=region,
        )
        kwargs: dict = {'service_name': 's3'}
        if endpoint_url:
            kwargs['endpoint_url'] = endpoint_url
        self.client = session.client(**kwargs)
        self._bucket_ready = False

    async def _ensure_bucket(self) -> None:
        if self._bucket_ready:
            return
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except ClientError:
            self.client.create_bucket(Bucket=self.bucket)
        self._bucket_ready = True

    async def _run_sync(self, func, *args, **kwargs):
        """Run a synchronous boto3 call in a thread executor to avoid blocking the event loop."""
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, partial(func, *args, **kwargs))

    async def store(self, path: str, data: bytes, content_type: str = 'application/octet-stream') -> str:
        await self._ensure_bucket()
        try:
            await self._run_sync(
                self.client.put_object, Bucket=self.bucket, Key=path, Body=data, ContentType=content_type
            )
            return f's3://{self.bucket}/{path}'
        except ClientError as e:
            raise StorageError(f'S3 store failed: {e}', path, e) from e

    async def retrieve(self, path: str) -> bytes:
        try:
            response = await self._run_sync(self.client.get_object, Bucket=self.bucket, Key=path)
            return response['Body'].read()
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                raise StorageError(f'File not found: {path}', path, e) from e
            raise StorageError(f'S3 retrieve failed: {e}', path, e) from e

    async def delete(self, path: str) -> None:
        try:
            await self._run_sync(self.client.delete_object, Bucket=self.bucket, Key=path)
        except ClientError as e:
            raise StorageError(f'S3 delete failed: {e}', path, e) from e

    async def exists(self, path: str) -> bool:
        try:
            await self._run_sync(self.client.head_object, Bucket=self.bucket, Key=path)
            return True
        except ClientError:
            return False

    async def list(self, prefix: str) -> builtins.list[str]:
        try:
            response = await self._run_sync(self.client.list_objects_v2, Bucket=self.bucket, Prefix=prefix)
            if 'Contents' not in response:
                return []
            return [obj['Key'] for obj in response['Contents']]
        except ClientError as e:
            raise StorageError(f'S3 list failed: {e}', prefix, e) from e

    async def get_url(self, path: str, expires_in: int = 3600) -> str:
        try:
            return await self._run_sync(
                self.client.generate_presigned_url,
                'get_object',
                Params={'Bucket': self.bucket, 'Key': path},
                ExpiresIn=expires_in,
            )
        except ClientError as e:
            raise StorageError(f'S3 URL generation failed: {e}', path, e) from e

    async def delete_prefix(self, prefix: str) -> None:
        try:
            objects = await self.list(prefix)
            if objects:
                await self._run_sync(
                    self.client.delete_objects,
                    Bucket=self.bucket,
                    Delete={'Objects': [{'Key': k} for k in objects]},
                )
        except ClientError as e:
            raise StorageError(f'S3 prefix delete failed: {e}', prefix, e) from e
