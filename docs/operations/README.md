# Production Operations

This directory contains operational documentation for running TamilOCR Backend in production.

## Contents

| Document | Description |
|----------|-------------|
| [Production Checklist](production-checklist.md) | Pre/post-deployment verification checklist |
| [Runbooks](runbooks.md) | Step-by-step operational procedures |
| [Incident Response](incident-response.md) | Incident severity levels, response process, common scenarios |
| [Monitoring Guide](monitoring-guide.md) | Key metrics, PromQL queries, Grafana dashboard recommendations |
| [Alerting](alerting.md) | Alert thresholds, rules, and runbook links |
| [Backup Strategy](backup-strategy.md) | PostgreSQL, Redis, file, and config backup procedures |
| [Disaster Recovery](disaster-recovery.md) | Recovery procedures for all failure scenarios |
| [Maintenance Guide](maintenance-guide.md) | Scheduled maintenance, routine operations, troubleshooting |
| [Operational FAQ](operational-faq.md) | Frequently asked operational questions |

## Quick Reference

```bash
# Full health check
curl -s http://localhost:8000/v1/health | python -m json.tool

# View logs
docker compose logs -f --tail=100

# Restart service
docker compose restart <service>

# Apply migrations
docker compose exec api alembic upgrade head

# Check worker status
docker compose exec worker celery -A tamilocr_backend.workers.celery_app status
```

## Service Details

### API Server
- Port: 8000
- Workers: 4 (configurable via `TAMILOCR_API_WORKERS`)
- Health: `/v1/health`, `/v1/ready`, `/v1/live`
- Metrics: `/v1/metrics`

### Celery Worker
- Concurrency: 2 (configurable)
- Queues: ocr, benchmark, training, dataset, knowledge, analytics
- Max tasks per child: 1000

### Celery Beat
- Schedules: knowledge sync (1h), analytics aggregation (24h)

### PostgreSQL
- Pool size: 20
- Max overflow: 10
- Pool recycle: 3600s
- SSL: prefer (configurable)

### Redis
- Max connections: 50
- Socket timeout: 5s
- Socket connect timeout: 5s
