# Disaster Recovery

## Server Loss

### Recovery Steps

1. Provision new server with same specs
2. Install dependencies: Docker, Docker Compose, Python 3.12+
3. Clone repository: `git clone <repo> && cd tamilocr-backend`
4. Restore `.env` from encrypted backup
5. Restore database from latest dump
6. Restore Redis from latest RDB
7. Restore uploaded files
8. Run migrations: `alembic upgrade head`
9. Start services: `docker compose up -d`
10. Verify health: `curl http://localhost:8000/v1/health`

### Expected RTO

- Automated: < 30 minutes
- Manual: < 2 hours

## Database Failure

### Symptoms

- Health check returns `database: unreachable`
- API returns 500 errors
- Workers fail to process jobs

### Recovery Steps

1. Check PostgreSQL container logs
2. Verify disk space: `df -h`
3. Try restart: `docker compose restart postgres`
4. If container won't start, restore from backup
5. Run `alembic upgrade head` after restore
6. Verify data integrity with application tests

### Point-in-Time Recovery

```bash
# Restore to specific timestamp
pg_restore --dbname=tamilocr \
  --format=custom \
  --clean \
  /backups/postgres/tamilocr_YYYYMMDD_HHMMSS.dump

# Apply WAL to specific point
cp /backups/postgres/wal/* /var/lib/postgresql/data/pg_wal/
```

## Redis Corruption

### Symptoms

- Health check returns `redis: unreachable`
- Rate limiting fails open
- Cache misses increase

### Recovery Steps

1. Stop Redis: `docker compose stop redis`
2. Remove corrupted data: `rm -rf /data/redis/*`
3. Restore from backup: `cp /backups/redis/dump_*.rdb /data/redis/dump.rdb`
4. Start Redis: `docker compose start redis`
5. Verify: `docker compose exec redis redis-cli ping`

## Storage Loss

### Local Storage

1. Restore files from backup: `rsync -avz /backups/storage/ /app/data/storage/`
2. Verify permissions: `chown -R tamilocr:tamilocr /app/data`

### S3/R2 Storage

1. Ensure bucket versioning is enabled
2. Restore from object version history
3. No application changes needed

## Worker Crash

### Symptoms

- Jobs stuck in `running` state
- Queue depth growing
- Health check shows `celery_worker: no_workers`

### Recovery Steps

1. Check worker logs: `docker compose logs worker --tail=50`
2. Restart worker: `docker compose restart worker`
3. If persistent, check for OOM: `docker compose logs worker | grep -i "killed\|oom"`
4. Increase memory limits in `docker-compose.yml` if needed
5. Clear stuck jobs manually via database

## Deployment Rollback

### Rollback Steps

1. Identify previous working version
2. Revert code: `git checkout <previous-tag>`
3. Revert database: `alembic downgrade <previous-revision>`
4. Rebuild: `docker compose build`
5. Restart: `docker compose up -d`
6. Verify: `curl http://localhost:8000/v1/health`

## Corrupted Configuration

### Recovery Steps

1. Check configuration: `docker compose config`
2. Compare with `.env.example`
3. Restore `.env` from backup
4. Validate: `docker compose run --rm api python -c "from tamilocr_backend.config import Settings; Settings()"`

## Expired Certificates

### TLS Termination

Certificates are managed by the reverse proxy (not the application).

The application itself does not terminate TLS.

For internal TLS (between services), regenerate internal CA certificates:

```bash
openssl req -x509 -nodes -days 365 -newkey rsa:4096 \
  -keyout /etc/ssl/private/tamilocr.key \
  -out /etc/ssl/certs/tamilocr.crt \
  -subj "/CN=tamilocr-backend"
```

## Secrets Rotation

### Rotate Secret Key

1. Generate new key: `python -c "import secrets; print(secrets.token_urlsafe(64))"`
2. Update `.env`: `TAMILOCR_SECRET_KEY=<new-key>`
3. Restart API: `docker compose restart api`
4. All existing JWT tokens become invalid — users must re-login

### Rotate Database Password

1. Update password in PostgreSQL
2. Update `.env`: `TAMILOCR_DATABASE_URL=new-url`
3. Restart all services: `docker compose up -d`
4. Update backup scripts with new credentials
