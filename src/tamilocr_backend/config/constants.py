# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from enum import StrEnum


class Environment(StrEnum):
    DEVELOPMENT = 'development'
    STAGING = 'staging'
    PRODUCTION = 'production'
    TESTING = 'testing'


class StorageBackend(StrEnum):
    LOCAL = 'local'
    S3 = 's3'


class OCREngineType(StrEnum):
    TESSERACT = 'tesseract'
    PADDLE_OCR = 'paddleocr'
    TROCR = 'trocr'
    EASY_OCR = 'easyocr'


class JobStatus(StrEnum):
    PENDING = 'pending'
    RUNNING = 'running'
    COMPLETED = 'completed'
    FAILED = 'failed'
    CANCELLED = 'cancelled'
    RETRYING = 'retrying'


class JobType(StrEnum):
    OCR = 'ocr'
    TRAINING = 'training'
    BENCHMARK = 'benchmark'
    DATASET_IMPORT = 'dataset_import'
    DATASET_EXPORT = 'dataset_export'
    EVALUATION = 'evaluation'
    REPORT = 'report'


class DatasetStatus(StrEnum):
    DRAFT = 'draft'
    VERIFIED = 'verified'
    RELEASED = 'released'
    DEPRECATED = 'deprecated'


class ModelStatus(StrEnum):
    EXPERIMENTAL = 'experimental'
    STAGING = 'staging'
    RELEASED = 'released'
    DEPRECATED = 'deprecated'


class ModelEngine(StrEnum):
    PADDLE_OCR = 'paddleocr'
    TESSERACT = 'tesseract'
    TROCR = 'trocr'
    EASY_OCR = 'easyocr'


class AnnotationLevel(StrEnum):
    PAGE = 'page'
    REGION = 'region'
    LINE = 'line'
    WORD = 'word'
    CHARACTER = 'character'


class GroundTruthTier(StrEnum):
    GOLD = 'gold'
    SILVER = 'silver'
    BRONZE = 'bronze'


class DocumentType(StrEnum):
    BOOK = 'book'
    NEWSPAPER = 'newspaper'
    GOVERNMENT = 'government'
    ACADEMIC = 'academic'
    HISTORICAL = 'historical'
    MAGAZINE = 'magazine'
    SIGNAGE = 'signage'
    HANDWRITTEN = 'handwritten'
    FORM = 'form'


class AnnotationFormat(StrEnum):
    CANONICAL_JSON = 'canonical_json'
    PADDLE_OCR = 'paddleocr'
    TESSERACT = 'tesseract'
    TROCR = 'trocr'
    EASY_OCR = 'easyocr'
    COCO_TEXT = 'coco_text'


class Role(StrEnum):
    ANONYMOUS = 'anonymous'
    USER = 'user'
    CONTRIBUTOR = 'contributor'
    MAINTAINER = 'maintainer'
    ADMIN = 'admin'
    SERVICE = 'service'


PAGINATION_DEFAULT_PAGE_SIZE = 20
PAGINATION_MAX_PAGE_SIZE = 100

TAMIL_UNICODE_START = 0x0B80
TAMIL_UNICODE_END = 0x0BFF
TAMIL_ACTIVE_CHARACTERS = 247

NFC_NORMALIZATION = 'NFC'

DEFAULT_RATE_LIMIT = 60
DEFAULT_RATE_LIMIT_WINDOW = 60

MAX_UPLOAD_SIZE_MB = 50
MAX_IMAGE_PIXELS = 10_000_000

# Platform module enums


class ContentStatus(StrEnum):
    DRAFT = 'draft'
    REVIEW = 'review'
    PUBLISHED = 'published'
    ARCHIVED = 'archived'


class ContentType(StrEnum):
    DOCUMENTATION = 'documentation'
    TUTORIAL = 'tutorial'
    ANNOUNCEMENT = 'announcement'
    RESEARCH_ARTICLE = 'research_article'
    PLATFORM_NEWS = 'platform_news'
    RELEASE_NOTE = 'release_note'
    BLOG_POST = 'blog_post'
    FAQ = 'faq'
    KNOWLEDGE_BASE = 'knowledge_base'


class KnowledgeSourceType(StrEnum):
    GITHUB = 'github'
    HUGGING_FACE = 'hugging_face'
    ARXIV = 'arxiv'
    PAPERS_WITH_CODE = 'papers_with_code'
    RSS_FEED = 'rss_feed'
    WEBSITE = 'website'
    PUBLIC_API = 'public_api'


class OrganizationRole(StrEnum):
    OWNER = 'owner'
    ADMIN = 'admin'
    MEMBER = 'member'
    VIEWER = 'viewer'


class ProjectStatus(StrEnum):
    ACTIVE = 'active'
    ARCHIVED = 'archived'
    COMPLETED = 'completed'
    ON_HOLD = 'on_hold'


class TaskStatus(StrEnum):
    BACKLOG = 'backlog'
    TODO = 'todo'
    IN_PROGRESS = 'in_progress'
    IN_REVIEW = 'in_review'
    DONE = 'done'
    CANCELLED = 'cancelled'


class TaskPriority(StrEnum):
    CRITICAL = 'critical'
    HIGH = 'high'
    MEDIUM = 'medium'
    LOW = 'low'


class AnalyticsEventType(StrEnum):
    PAGE_VIEW = 'page_view'
    API_REQUEST = 'api_request'
    OCR_PROCESSED = 'ocr_processed'
    MODEL_DOWNLOAD = 'model_download'
    DATASET_DOWNLOAD = 'dataset_download'
    BENCHMARK_RUN = 'benchmark_run'
    TRAINING_STARTED = 'training_started'
    TRAINING_COMPLETED = 'training_completed'
    USER_REGISTERED = 'user_registered'
    USER_LOGIN = 'user_login'
    CONTENT_PUBLISHED = 'content_published'
    KNOWLEDGE_SYNCED = 'knowledge_synced'
    SEARCH_PERFORMED = 'search_performed'


class SyncInterval(StrEnum):
    HOURLY = 'hourly'
    DAILY = 'daily'
    WEEKLY = 'weekly'
    MANUAL = 'manual'
