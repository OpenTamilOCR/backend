# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse, urlunparse

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from tamilocr_backend.config.constants import Environment, StorageBackend


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix='TAMILOCR_',
        env_file='.env',
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='forbid',
    )

    # Application
    app_name: str = Field(default='TamilOCR Backend', alias='TAMILOCR_APP_NAME')
    app_version: str = Field(default='0.1.0', alias='TAMILOCR_APP_VERSION')
    debug: bool = Field(default=False, alias='TAMILOCR_DEBUG')
    environment: Environment = Field(default=Environment.DEVELOPMENT, alias='TAMILOCR_ENVIRONMENT')
    log_level: str = Field(default='INFO', alias='TAMILOCR_LOG_LEVEL')

    # Database
    database_url: str = Field(alias='TAMILOCR_DATABASE_URL')
    database_pool_size: int = Field(default=20, alias='TAMILOCR_DATABASE_POOL_SIZE')
    database_max_overflow: int = Field(default=10, alias='TAMILOCR_DATABASE_MAX_OVERFLOW')
    database_pool_pre_ping: bool = Field(default=True, alias='TAMILOCR_DATABASE_POOL_PRE_PING')
    database_pool_timeout: int = Field(default=30, alias='TAMILOCR_DATABASE_POOL_TIMEOUT')
    database_connect_timeout: int = Field(default=10, alias='TAMILOCR_DATABASE_CONNECT_TIMEOUT')
    database_ssl_mode: str = Field(default='prefer', alias='TAMILOCR_DATABASE_SSL_MODE')
    database_pool_recycle: int = Field(default=3600, alias='TAMILOCR_DATABASE_POOL_RECYCLE')

    # Redis
    redis_url: str = Field(alias='TAMILOCR_REDIS_URL')
    redis_socket_timeout: int = Field(default=5, alias='TAMILOCR_REDIS_SOCKET_TIMEOUT')
    redis_socket_connect_timeout: int = Field(default=5, alias='TAMILOCR_REDIS_SOCKET_CONNECT_TIMEOUT')
    redis_max_connections: int = Field(default=50, alias='TAMILOCR_REDIS_MAX_CONNECTIONS')
    redis_retry_on_timeout: bool = Field(default=True, alias='TAMILOCR_REDIS_RETRY_ON_TIMEOUT')

    # Celery
    celery_broker_url: str = Field(alias='TAMILOCR_CELERY_BROKER_URL')
    celery_result_backend_url: str = Field(alias='TAMILOCR_CELERY_RESULT_BACKEND_URL')
    celery_worker_concurrency: int = Field(default=2, alias='TAMILOCR_CELERY_WORKER_CONCURRENCY')
    celery_task_soft_time_limit: int = Field(default=600, alias='TAMILOCR_CELERY_TASK_SOFT_TIME_LIMIT')
    celery_task_time_limit: int = Field(default=900, alias='TAMILOCR_CELERY_TASK_TIME_LIMIT')
    celery_beat_knowledge_sync_interval: int = Field(default=3600, alias='TAMILOCR_CELERY_BEAT_KNOWLEDGE_SYNC_INTERVAL')
    celery_beat_analytics_aggregate_interval: int = Field(
        default=86400, alias='TAMILOCR_CELERY_BEAT_ANALYTICS_AGGREGATE_INTERVAL'
    )

    # Security
    secret_key: str = Field(alias='TAMILOCR_SECRET_KEY')
    jwt_algorithm: str = Field(default='HS256', alias='TAMILOCR_JWT_ALGORITHM')
    jwt_expiration_minutes: int = Field(default=60, alias='TAMILOCR_JWT_EXPIRATION_MINUTES')
    jwt_refresh_expiration_days: int = Field(default=30, alias='TAMILOCR_JWT_REFRESH_EXPIRATION_DAYS')

    # Storage
    storage_backend: StorageBackend = Field(default=StorageBackend.LOCAL, alias='TAMILOCR_STORAGE_BACKEND')
    storage_local_path: str = Field(default='./data/storage', alias='TAMILOCR_STORAGE_LOCAL_PATH')
    storage_s3_endpoint_url: str | None = Field(default=None, alias='TAMILOCR_STORAGE_S3_ENDPOINT_URL')
    storage_s3_access_key_id: str | None = Field(default=None, alias='TAMILOCR_STORAGE_S3_ACCESS_KEY_ID')
    storage_s3_secret_access_key: str | None = Field(default=None, alias='TAMILOCR_STORAGE_S3_SECRET_ACCESS_KEY')
    storage_s3_region: str = Field(default='us-east-1', alias='TAMILOCR_STORAGE_S3_REGION')
    storage_s3_bucket: str = Field(default='tamilocr', alias='TAMILOCR_STORAGE_S3_BUCKET')

    # OpenTelemetry
    otel_enabled: bool = Field(default=False, alias='TAMILOCR_OTEL_ENABLED')
    otel_service_name: str = Field(default='tamilocr-backend', alias='TAMILOCR_OTEL_SERVICE_NAME')
    otel_exporter_otlp_endpoint: str = Field(
        default='http://localhost:4317', alias='TAMILOCR_OTEL_EXPORTER_OTLP_ENDPOINT'
    )

    # Rate Limiting
    rate_limit_enabled: bool = Field(default=True, alias='TAMILOCR_RATE_LIMIT_ENABLED')
    rate_limit_default: int = Field(default=60, alias='TAMILOCR_RATE_LIMIT_DEFAULT')
    rate_limit_window_seconds: int = Field(default=60, alias='TAMILOCR_RATE_LIMIT_WINDOW_SECONDS')

    # API
    api_host: str = Field(default='0.0.0.0', alias='TAMILOCR_API_HOST')
    api_port: int = Field(default=8000, alias='TAMILOCR_API_PORT')
    api_workers: int = Field(default=4, alias='TAMILOCR_API_WORKERS')
    api_cors_origins: list[str] = Field(default=['*'], alias='TAMILOCR_API_CORS_ORIGINS')
    api_max_upload_size_mb: int = Field(default=50, alias='TAMILOCR_API_MAX_UPLOAD_SIZE_MB')

    # OCR
    ocr_engine: str = Field(default='tesseract', alias='TAMILOCR_OCR_ENGINE')
    ocr_tesseract_path: str = Field(default='/usr/bin/tesseract', alias='TAMILOCR_OCR_TESSERACT_PATH')
    ocr_max_image_pixels: int = Field(default=10_000_000, alias='TAMILOCR_OCR_MAX_IMAGE_PIXELS')
    ocr_temp_directory: str = Field(default='/tmp/ocr', alias='TAMILOCR_OCR_TEMP_DIRECTORY')
    ocr_language: str = Field(default='tam', alias='TAMILOCR_OCR_LANGUAGE')

    # Integrations
    github_token: str | None = Field(default=None, alias='TAMILOCR_GITHUB_TOKEN')
    huggingface_token: str | None = Field(default=None, alias='TAMILOCR_HUGGINGFACE_TOKEN')

    # Search
    search_backend: str = Field(default='postgres', alias='TAMILOCR_SEARCH_BACKEND')

    # Metrics / Monitoring
    metrics_endpoint: str = Field(default='/v1/metrics', alias='TAMILOCR_METRICS_ENDPOINT')

    @field_validator('log_level')
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        allowed = {'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'}
        if v.upper() not in allowed:
            raise ValueError(f'Invalid log level: {v}. Must be one of {allowed}')
        return v.upper()

    @model_validator(mode='after')
    def validate_production(self) -> Settings:
        if self.environment == Environment.PRODUCTION:
            if self.secret_key in ('change-me', 'dev-secret-key-do-not-use-in-production', ''):
                raise ValueError('TAMILOCR_SECRET_KEY must be set to a strong secret in production environment')
            if '*' in self.api_cors_origins:
                raise ValueError('TAMILOCR_API_CORS_ORIGINS cannot contain wildcard "*" in production environment')
            if self.debug:
                raise ValueError('TAMILOCR_DEBUG cannot be true in production environment')
        return self

    @property
    def is_development(self) -> bool:
        return self.environment == Environment.DEVELOPMENT

    @property
    def is_production(self) -> bool:
        return self.environment == Environment.PRODUCTION

    @property
    def is_testing(self) -> bool:
        return self.environment == Environment.TESTING

    @property
    def storage_local_path_resolved(self) -> Path:
        return Path(self.storage_local_path).resolve()

    @property
    def database_url_sync(self) -> str:
        parsed = urlparse(self.database_url)
        scheme = parsed.scheme
        if '+' in scheme:
            scheme = scheme.split('+')[0]
        return urlunparse(parsed._replace(scheme=scheme))


def get_settings() -> Settings:
    return Settings()
