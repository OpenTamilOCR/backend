# Alerting Recommendations

## Critical Alerts (Pager)

| Condition | Threshold | Metric | Response |
|-----------|-----------|--------|----------|
| API unavailable | 0/1 replicas responding | `probe_success` | Check Docker, restart API |
| Database unavailable | Health check fails 3x | `tamilocr_db_health` | Check PostgreSQL, failover |
| Redis unavailable | Health check fails 3x | `tamilocr_redis_health` | Check Redis, restore RDB |
| Queue backlog | > 1000 unacknowledged | `tamilocr_queue_depth` | Scale workers, check worker health |
| Worker offline | 0 active workers | `tamilocr_worker_tasks_active` | Restart workers, check OOM |
| 5xx error rate | > 5% in 5 minutes | `tamilocr_http_requests_total{status=~"5.."}` | Check logs, rollback if needed |
| OCR failure rate | > 10% in 15 minutes | `tamilocr_ocr_jobs_total{status="failed"}` | Check OCR engine, image quality |

## Warning Alerts (Business Hours)

| Condition | Threshold | Metric | Response |
|-----------|-----------|--------|----------|
| High latency (p99) | > 2s for 5 minutes | `tamilocr_http_request_duration_seconds` | Check DB queries, scale |
| OCR latency (p99) | > 60s for 5 minutes | `tamilocr_ocr_job_duration_seconds` | Check OCR engine, image size |
| Database pool exhaustion | > 80% pool used | `tamilocr_db_pool_size` | Check connections, increase pool |
| Memory usage | > 80% of limit | `container_memory_usage_bytes` | Check for leaks, increase limit |
| Disk usage | > 80% | `container_fs_usage_bytes` | Clean up, expand volume |
| Celery beat offline | No heartbeat in 5 min | `tamilocr_celery_beat_health` | Restart beat |

## Info Alerts (Dashboard)

| Condition | Threshold |
|-----------|-----------|
| Queue depth rising | > 100 pending for 10 minutes |
| Worker task rate | Significant drop from baseline |
| Database connections | > 50 active connections |
| Redis memory | > 70% of maxmemory |
| Certificate expiry | < 30 days remaining |
| Backup age | > 36 hours since last backup |

## Prometheus Recording Rules

```yaml
groups:
  - name: tamilocr
    rules:
      - record: job:ocr_error_rate:5m
        expr: rate(tamilocr_ocr_jobs_total{status="failed"}[5m]) / rate(tamilocr_ocr_jobs_total[5m])

      - record: job:http_error_rate:5m
        expr: rate(tamilocr_http_requests_total{status=~"5.."}[5m]) / rate(tamilocr_http_requests_total[5m])

      - record: job:p99_latency:5m
        expr: histogram_quantile(0.99, rate(tamilocr_http_request_duration_seconds_bucket[5m]))
```

## Prometheus Alert Rules

```yaml
groups:
  - name: tamilocr-alerts
    rules:
      - alert: APIUnavailable
        expr: probe_success{job="tamilocr-api"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "API is unreachable"

      - alert: DatabaseUnavailable
        expr: tamilocr_db_pool_size == -1
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Database is unreachable"

      - alert: HighErrorRate
        expr: rate(tamilocr_http_requests_total{status=~"5.."}[5m]) / rate(tamilocr_http_requests_total[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High HTTP 5xx error rate"

      - alert: QueueBacklog
        expr: tamilocr_queue_depth > 1000
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Queue depth exceeds 1000"

      - alert: HighOCRLatency
        expr: histogram_quantile(0.99, rate(tamilocr_ocr_job_duration_seconds_bucket[5m])) > 60
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "OCR p99 latency exceeds 60s"
```

## Runbook Integration

Each alert should link to the relevant runbook:

- APIUnavailable → [Runbooks: Application Startup](runbooks.md#application-startup)
- DatabaseUnavailable → [Runbooks: Database Recovery](runbooks.md#database-recovery)
- WorkerOffline → [Runbooks: Worker Restart](runbooks.md#worker-restart)
- QueueBacklog → [Runbooks: Worker Restart](runbooks.md#worker-restart)
