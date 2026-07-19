# Maintenance Guide

## Scheduled Maintenance

### Database Maintenance

```sql
-- Analyze tables for query planner
ANALYZE;

-- Reindex (during low traffic)
REINDEX DATABASE tamilocr;

-- Vacuum (during low traffic)
VACUUM ANALYZE;

-- Check table bloat
SELECT
  schemaname, tablename,
  pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as total_size
FROM pg_tables
WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

### Log Rotation

Docker Compose logging configuration:

```yaml
x-default-logging:
  driver: local
  options:
    max-size: "10m"
    max-file: "3"
```

### Certificate Renewal

Certificate renewal is handled by the reverse proxy (e.g., Cloudflare, Let's Encrypt).

For manual renewal:

```bash
# Check expiry
openssl x509 -enddate -noout -in /etc/ssl/certs/tamilocr.crt

# Renew (Let's Encrypt)
certbot renew --deploy-hook "docker compose restart api"
```

## Routine Operations

### Application Version Upgrade

```bash
# 1. Pull latest
git pull origin main

# 2. Check migrations
docker compose exec api alembic check

# 3. Rebuild
docker compose build

# 4. Apply migrations (if any)
docker compose run --rm api alembic upgrade head

# 5. Restart services
docker compose up -d

# 6. Verify
curl -f http://localhost:8000/v1/health
```

### Dependency Updates

```bash
# Update Python dependencies
pip install -e ".[dev]"
pip freeze > requirements.txt  # if using requirements.txt

# Rebuild Docker images
docker compose build --no-cache
```

### Cache Invalidation

```bash
# Clear all Redis caches
docker compose exec redis redis-cli FLUSHALL

# Clear specific pattern
docker compose exec redis redis-cli --scan --pattern "cache:*" | xargs docker compose exec redis redis-cli DEL
```

## Troubleshooting

### Container Crash Loop

```bash
# Check exit status
docker compose ps -a

# Check logs
docker compose logs --tail=50 <service>

# Check resource limits
docker inspect <container> | jq '.[0].HostConfig.Resources'

# Start with debug mode
TAMILOCR_LOG_LEVEL=DEBUG docker compose up -d
```

### Network Issues

```bash
# Test connectivity between services
docker compose exec api curl -f http://redis:6379/
docker compose exec api curl -f http://postgres:5432/

# Check DNS resolution
docker compose exec api getent hosts redis

# Check network
docker compose exec api ping -c 1 redis
```

### Application Hangs

```bash
# Capture thread dump
docker compose exec api python -c "
import threading
import sys
for thread_id, frame in sys._current_frames().items():
    print(f'Thread {thread_id}:')
    for filename, lineno, name, line in traceback.extract_stack(frame):
        print(f'  {filename}:{lineno} {name}')
"

# Check asyncio tasks
docker compose exec api python -c "
import asyncio
for task in asyncio.all_tasks():
    print(f'Task {task.get_name()}: {task.get_coro()}')
"
```
