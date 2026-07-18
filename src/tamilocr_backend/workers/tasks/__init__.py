# Copyright (c) OpenTamilOCR Contributors
# SPDX-License-Identifier: Apache-2.0

from tamilocr_backend.workers.tasks.analytics_aggregation import analytics_aggregate
from tamilocr_backend.workers.tasks.benchmark import benchmark_task
from tamilocr_backend.workers.tasks.dataset import dataset_processing_task
from tamilocr_backend.workers.tasks.knowledge_sync import knowledge_sync_all, knowledge_sync_source
from tamilocr_backend.workers.tasks.ocr import ocr_task
from tamilocr_backend.workers.tasks.training import training_task

__all__ = [
    'analytics_aggregate',
    'benchmark_task',
    'dataset_processing_task',
    'knowledge_sync_all',
    'knowledge_sync_source',
    'ocr_task',
    'training_task',
]
