# Production Troubleshooting Guide

## Deployment Failures

### Symptom: `docker compose up` fails

**Possible causes**:
1. Invalid Docker Compose configuration
2. Port conflicts (port 80/443 already in use)
3. Missing environment variables

**Check**:
```bash
# Validate configuration
docker compose config --quiet

# Check port conflicts
sudo lsof -i :80
sudo lsof -i :443
sudo lsof -i :8000

# Verify .env file
./scripts/verify.sh
```

**Fix**:
```bash
# Stop conflicting services
sudo systemctl stop nginx  # if Nginx is running

# Or change ports in .env
TAMILOCR_API_PORT=8080
```

### Symptom: Image build fails

**Check**:
```bash
# Build without cache to see full output
docker compose build --no-cache api
```

**Common issues**:
- `tesseract-ocr-tam` package not available: Verify Ubuntu version compatibility
- Pip dependency resolution fails: Check `pyproject.toml` for conflicting versions
- Out of disk space: `df -h` and clean up: `docker system prune -f`

## API Issues

### Symptom: API container crashes on startup

**Check logs**:
```bash
docker compose logs api --tail=50
```

**Common causes**:
1. Database unreachable: Verify Supabase connection string and IP allowlist
2. Migration failure: Check `alembic upgrade head` output
3. Missing secret: Verify `TAMILOCR_SECRET_KEY` is set
4. Invalid CORS config: No wildcards allowed in production

**Fix**:
```bash
# Test database connection
docker compose exec api python3 -c "
from sqlalchemy.ext.asyncio import create_async_engine
import asyncio
async def test():
    engine = create_async_engine('${TAMILOCR_DATABASE_URL}')
    async with engine.connect() as conn:
        await conn.execute(text('SELECT 1'))
    print('Database connection OK')
asyncio.run(test())
"

# Check if Supabase allows your IP
# Log into Supabase dashboard → Database → Connection pooling
# Add your droplet's IP to the allowlist
```

### Symptom: Health check returns `degraded`

**Check each component**:
```bash
curl -s http://localhost:8000/v1/health | python3 -m json.tool
```

**Individual component troubleshooting**:

| Component | Status | Action |
|-----------|--------|--------|
| database | `unreachable` | Verify Supabase connection, IP allowlist, SSL mode |
| redis | `unreachable` | `docker compose logs redis`, `docker compose exec redis redis-cli ping` |
| storage | `unreachable` | Check storage path permissions, disk space |
| celery_worker | `unreachable` | `docker compose logs worker --tail=20` |
| celery_beat | `unreachable` | `docker compose logs beat --tail=20` |

### Symptom: API returns 502 Bad Gateway (via Caddy)

**Check**:
```bash
# Check if API is running
docker compose ps api

# Check Caddy logs
tail -f /var/log/caddy/tamilocr-access.log

# Verify API responds directly
curl -s http://localhost:8000/v1/live
```

**Fix**:
```bash
# Restart Caddy
docker compose restart caddy

# Or restart the API
docker compose restart api
```

## Database Issues

### Symptom: Too many connections

**Supabase free tier**: 15 connections max. If exceeded:

```bash
# Reduce pool size in .env
TAMILOCR_DATABASE_POOL_SIZE=5
TAMILOCR_DATABASE_MAX_OVERFLOW=2

# Restart
docker compose up -d
```

### Symptom: Migration fails

**Check**:
```bash
# See migration history
docker compose exec api alembic history

# Check current state
docker compose exec api alembic current

# Run migration with verbose output
docker compose exec api alembic upgrade head --sql
```

**If migration is stuck**:
```bash
# Manually mark migration as applied (CAUTION)
docker compose exec api alembic stamp <revision>

# Or downgrade
docker compose exec api alembic downgrade -1
```

### Symptom: Database connection timeout

**Check**:
```bash
# Verify Supabase is reachable
docker compose exec api ping -c 3 <supabase-host>

# Check DNS resolution
docker compose exec api nslookup <supabase-host>

# Verify SSL connection
docker compose exec api openssl s_client -connect <supabase-host>:6543 -servername <supabase-host>
```

## Redis Issues

### Symptom: Redis connection refused

```bash
# Check if Redis is running
docker compose ps redis

# View Redis logs
docker compose logs redis --tail=20

# Test connectivity from API container
docker compose exec api redis-cli -h redis -p 6379 ping
```

### Symptom: Redis out of memory

```bash
# Check Redis memory usage
docker compose exec redis redis-cli INFO memory

# Increase memory limit in .env
TAMILOCR_REDIS_MEMORY_LIMIT=512M

# Recreate Redis container (data persists via volume)
docker compose up -d redis
```

### Symptom: Redis persistence warnings

```bash
# Check AOF/RDB status
docker compose exec redis redis-cli INFO persistence

# Verify disk space
df -h /opt/tamilocr/data/redis
```

## Worker Issues

### Symptom: Worker not processing tasks

```bash
# Check worker logs
docker compose logs worker --tail=50

# Check Celery status
docker compose exec worker celery -A tamilocr_backend.workers.celery_app status

# Inspect active queues
docker compose exec worker celery -A tamilocr_backend.workers.celery_app inspect active

# Check queue depth
docker compose exec redis redis-cli -n 1 LLEN celery
```

**Fix**:
```bash
# Restart worker
docker compose restart worker

# Increase concurrency if queue is growing
# Edit .env: TAMILOCR_CELERY_WORKER_CONCURRENCY=4
docker compose up -d
```

## Caddy Issues

### Symptom: Certificate provisioning fails

```bash
# Check Caddy logs
docker compose logs caddy --tail=50

# Verify DNS is correctly configured
dig api.tamilocr.org
# Should return your server IP (via Cloudflare proxy)

# Verify port 80 and 443 are accessible
curl -I http://api.tamilocr.org
```

**Common causes**:
- DNS not propagated (wait for Cloudflare propagation)
- Port 80 blocked by firewall
- Domain not pointing to this server
- Cloudflare proxy enabled but SSL is not Full (Strict)

## Security Issues

### Symptom: SSH brute force attempts

**Fail2Ban is already configured. Check status:**
```bash
sudo fail2ban-client status sshd
```

### Symptom: Suspicious traffic to API

**Check**:
```bash
# View Caddy access logs
tail -100 /var/log/caddy/tamilocr-access.log

# Check API rate limit logs
docker compose logs api | grep "rate_limit"

# Block IP with Cloudflare WAF
# Go to Cloudflare Dashboard → Security → WAF → Create Rule
```

## System Issues

### Symptom: Disk space running low

```bash
# Check disk usage
df -h

# Find large Docker artifacts
docker system df

# Clean up
docker system prune -f --filter "until=24h"
docker image prune -f --filter "until=72h"

# Check backup disk usage
du -sh /opt/tamilocr/data/backups/

# Remove old backups (keeps last 30 days)
find /opt/tamilocr/data/backups -maxdepth 1 -type d -mtime +30 -exec rm -rf {} +
```

### Symptom: High memory usage

```bash
# Check per-service memory
docker stats --no-stream

# Check system memory
free -h

# Check swap usage
swapon --show
```

**Solutions**:
- Reduce worker concurrency
- Reduce API workers
- Increase droplet size
- Move Redis to external service

### Symptom: Process not responding

```bash
# Check running processes
docker compose ps

# Force restart
docker compose stop <service> --timeout 30
docker compose rm -f <service>
docker compose up -d <service>

# If Docker itself is stuck
sudo systemctl restart docker
```

## Application-Level Issues

### Symptom: OCR fails or returns errors

```bash
# Check tesseract installation
docker compose exec api tesseract --version
docker compose exec api tesseract --list-langs

# Check OCR logs
docker compose logs api | grep -i ocr

# Test OCR directly
docker compose exec api /bin/bash -c "echo test > /tmp/test.png && tesseract /tmp/test.png stdout"
```

### Symptom: Rate limiting too aggressive

```bash
# Increase limits in .env
TAMILOCR_RATE_LIMIT_DEFAULT=120
TAMILOCR_RATE_LIMIT_WINDOW_SECONDS=60

docker compose up -d
```

## Recovery Steps

### Minimal recovery (quickest path to restore service)

```bash
# 1. Restart all services
docker compose restart

# 2. If that fails, recreate
docker compose down --timeout 30
docker compose up -d

# 3. If that fails, rebuild and redeploy
./scripts/deploy.sh --no-cache

# 4. If everything fails
docker compose down -v  # WARNING: removes volumes
# Restore from backup: ./scripts/restore.sh --backup-dir <backup>
```

### Contact Information

| Role | Contact |
|------|---------|
| DevOps / SRE | (ops channel) |
| Backend Lead | (dev channel) |
| Supabase Support | https://supabase.com/support |
| DigitalOcean Support | https://cloud.digitalocean.com/support |
| Cloudflare Support | https://support.cloudflare.com |
