# Production Runbooks

## Application Startup

```bash
# 1. Verify environment
docker compose config
env | grep TAMILOCR_

# 2. Start all services
docker compose up -d

# 3. Check logs for errors
docker compose logs --tail=50

# 4. Verify health
curl -f http://localhost:8000/v1/health
curl -f http://localhost:8000/v1/ready
curl -f http://localhost:8000/v1/live

# 5. Run migrations if needed
docker compose exec api alembic upgrade head
```

## Application Shutdown

```bash
# Graceful shutdown (30s timeout per service)
docker compose down --timeout 30

# Force shutdown (if graceful fails)
docker compose down --timeout 0
```

## Database Migration

```bash
# Check pending migrations
docker compose exec api alembic check

# Apply migrations
docker compose exec api alembic upgrade head

# Check migration history
docker compose exec api alembic history

# Rollback one migration
docker compose exec api alembic downgrade -1

# Rollback to specific version
docker compose exec api alembic downgrade <revision_id>
```

## Rollback

```bash
# 1. Identify current and target versions
git log --oneline -5
git tag -l

# 2. Revert code
git checkout v0.0.1

# 3. Rebuild
docker compose build

# 4. Revert database (if schema changed)
docker compose exec api alembic downgrade <previous_revision>

# 5. Restart
docker compose up -d

# 6. Verify
curl -f http://localhost:8000/v1/health
```

## Worker Restart

```bash
# Restart all workers
docker compose restart worker beat

# Check worker status
docker compose exec worker celery -A tamilocr_backend.workers.celery_app status

# Inspect active tasks
docker compose exec worker celery -A tamilocr_backend.workers.celery_app inspect active

# Inspect reserved tasks
docker compose exec worker celery -A tamilocr_backend.workers.celery_app inspect reserved

# Purge all tasks (use with extreme caution)
docker compose exec worker celery -A tamilocr_backend.workers.celery_app purge -f
```

## Celery Beat Restart

```bash
# Check scheduled tasks
docker compose exec beat celery -A tamilocr_backend.workers.celery_app inspect scheduled

# Restart beat
docker compose restart beat

# Verify beat is scheduling
docker compose logs beat --tail=20
```

## Redis Restart

```bash
# Warning: clears all caches and active sessions
docker compose restart redis

# Verify
docker compose exec redis redis-cli ping

# Check memory usage
docker compose exec redis redis-cli INFO memory

# Flush specific database (use with caution)
docker compose exec redis redis-cli -n 0 FLUSHDB
```

## Database Recovery

### From Dump

```bash
# 1. Stop API (to prevent writes)
docker compose stop api worker beat

# 2. Restore database
cat /backups/postgres/latest.dump | docker compose exec -T postgres psql -U tamilocr

# 3. Run migrations (to catch any schema changes made after backup)
docker compose exec api alembic upgrade head

# 4. Start services
docker compose start api worker beat
```

### From WAL Archive

```bash
# Restore to specific point in time
docker compose exec -T postgres pg_restore \
  --dbname=tamilocr \
  --format=custom \
  --clean \
  /backups/postgres/tamilocr_YYYYMMDD_HHMMSS.dump
```

## Log Inspection

```bash
# Recent errors
docker compose logs --tail=100 | grep -i "error\|exception\|traceback"

# Follow all logs
docker compose logs -f

# Follow specific service
docker compose logs -f api

# Specific time range
docker compose logs --since=10m

# Search for request ID
docker compose logs api | grep "<request-id>"

# Worker task logs
docker compose logs worker | grep "task_id="

# Resource usage
docker stats --no-stream
```

## Health Verification

```bash
# Full health check
curl -s http://localhost:8000/v1/health | python -m json.tool

# Readiness probe
curl -s http://localhost:8000/v1/ready | python -m json.tool

# Liveness probe
curl -s http://localhost:8000/v1/live | python -m json.tool

# Prometheus metrics
curl -s http://localhost:8000/v1/metrics | head -50
```
