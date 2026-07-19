# Monitoring Guide

## Key Metrics

### Application Health

| Metric | Type | Description |
|--------|------|-------------|
| `tamilocr_application_uptime_seconds` | Gauge | Seconds since application started |
| `tamilocr_application_startup_timestamp` | Gauge | Unix timestamp of startup |

### HTTP

| Metric | Type | Labels |
|--------|------|--------|
| `tamilocr_http_requests_total` | Counter | method, path, status |
| `tamilocr_http_request_duration_seconds` | Histogram | method, path |

Default buckets: 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0

### OCR

| Metric | Type | Labels |
|--------|------|--------|
| `tamilocr_ocr_jobs_total` | Counter | status (completed, failed) |
| `tamilocr_ocr_job_duration_seconds` | Histogram | engine |

### Workers

| Metric | Type | Labels |
|--------|------|--------|
| `tamilocr_worker_tasks_total` | Counter | task_name, status |
| `tamilocr_worker_tasks_active` | Gauge | task_name |

### Database

| Metric | Type | Description |
|--------|------|-------------|
| `tamilocr_db_pool_size` | Gauge | Current pool connections |
| `tamilocr_db_pool_overflow` | Gauge | Overflow connections |

### Redis

| Metric | Type | Description |
|--------|------|-------------|
| `tamilocr_redis_connected_clients` | Gauge | Active Redis connections |

### Queue

| Metric | Type | Labels |
|--------|------|--------|
| `tamilocr_queue_depth` | Gauge | queue (ocr, benchmark, training, dataset, knowledge, analytics) |

### Storage

| Metric | Type | Labels |
|--------|------|--------|
| `tamilocr_storage_operations_total` | Counter | operation (store, retrieve, delete, list), backend (local, s3) |

### Search

| Metric | Type | Labels |
|--------|------|--------|
| `tamilocr_search_operations_total` | Counter | operation (index, search, delete) |

## PromQL Queries

```promql
# HTTP error rate (last 5 min)
rate(tamilocr_http_requests_total{status=~"5.."}[5m])

# p99 latency
histogram_quantile(0.99, rate(tamilocr_http_request_duration_seconds_bucket[5m]))

# OCR failure rate
rate(tamilocr_ocr_jobs_total{status="failed"}[15m])

# Queue depth by queue
tamilocr_queue_depth

# Active workers
sum(tamilocr_worker_tasks_active)

# Database connections
tamilocr_db_pool_size

# Application uptime
tamilocr_application_uptime_seconds
```

## Grafana Dashboard Recommendations

### Row 1: Health Overview
- API uptime (stat)
- Database status (stat)
- Redis status (stat)
- Worker count (stat)

### Row 2: HTTP Performance
- Request rate (graph)
- Error rate (graph)
- p50/p95/p99 latency (graph)
- Status code breakdown (stacked bar)

### Row 3: OCR Pipeline
- OCR job rate (graph)
- OCR success/failure rate (graph)
- OCR p50/p95 duration (graph)
- OCR jobs by engine (bar)

### Row 4: Workers & Queues
- Active tasks (graph)
- Queue depth by queue (stacked area)
- Task completion rate (graph)
- Worker count (stat)

### Row 5: Database & Redis
- DB pool usage (gauge)
- Active connections (graph)
- Redis connected clients (stat)
- Redis memory usage (gauge)

### Row 6: Storage & Search
- Storage operations rate (graph)
- Search operations rate (graph)
- Storage latency (graph)

## Health Check Monitoring

Prometheus blackbox-exporter configuration:

```yaml
modules:
  http_2xx:
    prober: http
    timeout: 10s
    http:
      valid_status_codes: [200]
      method: GET
```

Endpoints to monitor:
- `http://api:8000/v1/live` — Liveness (30s interval)
- `http://api:8000/v1/ready` — Readiness (60s interval)
- `http://api:8000/v1/health` — Health (60s interval)
- `http://api:8000/v1/metrics` — Metrics scrape (15s interval)
