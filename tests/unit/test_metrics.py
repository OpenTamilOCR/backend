from __future__ import annotations

import pytest
from prometheus_client import Counter, Gauge, Histogram, generate_latest


class TestMetricsInitialization:
    def test_http_requests_total_metric(self):
        from tamilocr_backend.api.v1.health import http_requests_total

        assert isinstance(http_requests_total, Counter)
        assert http_requests_total._type == 'counter'

    def test_http_request_duration_metric(self):
        from tamilocr_backend.api.v1.health import http_request_duration_seconds

        assert isinstance(http_request_duration_seconds, Histogram)
        assert http_request_duration_seconds._type == 'histogram'

    def test_ocr_jobs_total_metric(self):
        from tamilocr_backend.api.v1.health import ocr_jobs_total

        assert isinstance(ocr_jobs_total, Counter)
        assert ocr_jobs_total._type == 'counter'

    def test_ocr_job_duration_metric(self):
        from tamilocr_backend.api.v1.health import ocr_job_duration_seconds

        assert isinstance(ocr_job_duration_seconds, Histogram)
        assert ocr_job_duration_seconds._type == 'histogram'

    def test_worker_tasks_total_metric(self):
        from tamilocr_backend.api.v1.health import worker_tasks_total

        assert isinstance(worker_tasks_total, Counter)
        assert worker_tasks_total._type == 'counter'

    def test_worker_tasks_active_metric(self):
        from tamilocr_backend.api.v1.health import worker_tasks_active

        assert isinstance(worker_tasks_active, Gauge)
        assert worker_tasks_active._type == 'gauge'

    def test_db_pool_size_metric(self):
        from tamilocr_backend.api.v1.health import db_pool_size

        assert isinstance(db_pool_size, Gauge)
        assert db_pool_size._type == 'gauge'

    def test_queue_depth_metric(self):
        from tamilocr_backend.api.v1.health import queue_depth

        assert isinstance(queue_depth, Gauge)
        assert queue_depth._type == 'gauge'

    def test_storage_operations_metric(self):
        from tamilocr_backend.api.v1.health import storage_operations_total

        assert isinstance(storage_operations_total, Counter)
        assert storage_operations_total._type == 'counter'

    def test_search_operations_metric(self):
        from tamilocr_backend.api.v1.health import search_operations_total

        assert isinstance(search_operations_total, Counter)
        assert search_operations_total._type == 'counter'

    def test_application_uptime_metric(self):
        from tamilocr_backend.api.v1.health import application_uptime_seconds

        assert isinstance(application_uptime_seconds, Gauge)
        assert application_uptime_seconds._type == 'gauge'

    def test_application_startup_metric(self):
        from tamilocr_backend.api.v1.health import application_startup_timestamp

        assert isinstance(application_startup_timestamp, Gauge)
        assert application_startup_timestamp._type == 'gauge'


class TestMetricsLabels:
    def test_http_requests_labels(self):
        from tamilocr_backend.api.v1.health import http_requests_total

        http_requests_total.labels(method='GET', path='/test', status=200).inc()
        assert http_requests_total._metrics

    def test_ocr_jobs_labels(self):
        from tamilocr_backend.api.v1.health import ocr_jobs_total

        ocr_jobs_total.labels(status='completed').inc()
        ocr_jobs_total.labels(status='failed').inc()
        assert ocr_jobs_total._metrics

    def test_worker_tasks_labels(self):
        from tamilocr_backend.api.v1.health import worker_tasks_total

        worker_tasks_total.labels(task_name='ocr_task', status='completed').inc()
        assert worker_tasks_total._metrics


class TestMetricsEndpoint:
    def test_metrics_endpoint_returns_data(self):
        from tamilocr_backend.api.v1.health import application_uptime_seconds

        application_uptime_seconds.set(12345)
        output = generate_latest().decode('utf-8')
        assert 'tamilocr_application_uptime_seconds' in output

    def test_metrics_are_namespaced(self):
        output = generate_latest().decode('utf-8')
        tamilocr_lines = [l for l in output.split('\n') if l.startswith('tamilocr_')]
        assert len(tamilocr_lines) > 0
