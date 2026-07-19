# Incident Response Guide

## Severity Levels

| Level | Definition | Response Time | Examples |
|-------|-----------|---------------|----------|
| SEV1 | Complete service outage | Immediate | API down, DB failure, data loss |
| SEV2 | Partial degradation | < 1 hour | High latency, worker offline, queue backlog |
| SEV3 | Minor issue | < 8 hours | Non-critical bug, cosmetic issue |
| SEV4 | Low priority | < 5 days | Technical debt, feature request |

## Incident Response Process

### 1. Detection

Incidents are detected via:
- Alertmanager notifications
- Health check monitoring (every 30s)
- Log monitoring (error rate spikes)
- User reports

### 2. Initial Assessment (5 min)

```bash
# Check overall health
curl -s http://localhost:8000/v1/health | python -m json.tool

# Check recent errors
docker compose logs --tail=50 --since=10m

# Check resource usage
docker stats --no-stream

# Check disk space
df -h
```

### 3. Containment (15 min)

```bash
# Scale down non-critical services
docker compose stop beat

# Increase log level for debugging
export TAMILOCR_LOG_LEVEL=DEBUG
docker compose up -d api

# Prepare rollback
git stash
docker compose build
docker compose up -d
```

### 4. Root Cause Analysis

```bash
# Application logs
docker compose logs api --since=30m | grep -i error

# Worker logs
docker compose logs worker --since=30m | grep -i "traceback\|failed"

# Database logs
docker compose logs postgres --since=30m | grep -i "error\|fatal"

# Resource monitoring
docker stats --no-stream $(docker compose ps -q)
```

### 5. Resolution

Apply the relevant runbook procedure.

### 6. Post-Mortem

For SEV1 and SEV2 incidents, document:

1. **Summary**: What happened and impact
2. **Timeline**: Detection → containment → resolution
3. **Root cause**: What caused the incident
4. **Resolution**: What fixed it
5. **Prevention**: What changes prevent recurrence
6. **Action items**: Tracked as GitHub issues

## Common Incident Scenarios

### High CPU / Memory

```bash
# Identify the container
docker stats

# Check process within container
docker compose exec api top -bn1

# Restart the service
docker compose restart <service>

# Increase resource limits in docker-compose.yml
```

### Disk Full

```bash
# Check disk usage
df -h

# Check log sizes
docker compose logs --tail=0 2>/dev/null | wc -l

# Clean up old logs
docker compose logs --no-color > /dev/null 2>&1
docker system prune -f

# Remove old backups
find /backups -name "*.dump" -mtime +30 -delete
```

### Slow Queries

```bash
# Enable query logging
docker compose exec -T postgres psql -U tamilocr -c "SET log_min_duration_statement = 1000;"

# Check slow query log
docker compose logs postgres | grep "duration:"

# Check active queries
docker compose exec -T postgres psql -U tamilocr -c "SELECT pid, now() - pg_stat_activity.query_start AS duration, query, state FROM pg_stat_activity WHERE state != 'idle' ORDER BY duration DESC LIMIT 10;"

# Kill a stuck query
docker compose exec -T postgres psql -U tamilocr -c "SELECT pg_terminate_backend(<pid>);"
```
