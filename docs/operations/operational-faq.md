# Operational FAQ

## General

**Q: How do I check if the application is healthy?**

```bash
curl -s http://localhost:8000/v1/health | python -m json.tool
```

**Q: How do I view logs?**

```bash
docker compose logs -f api     # API logs
docker compose logs -f worker  # Worker logs
docker compose logs -f beat    # Beat logs
```

**Q: How do I restart a service?**

```bash
docker compose restart <service>
```

**Q: How do I scale workers?**

```bash
docker compose up -d --scale worker=4
```

## Database

**Q: How do I run database migrations?**

```bash
docker compose exec api alembic upgrade head
```

**Q: How do I create a new migration?**

```bash
docker compose exec api alembic revision --autogenerate -m "description"
```

**Q: How do I rollback a migration?**

```bash
docker compose exec api alembic downgrade -1
```

## Configuration

**Q: How do I change configuration?**

Edit `.env` file and restart the service:

```bash
docker compose restart api
```

**Q: How do I validate configuration?**

```bash
docker compose run --rm api python -c "
from tamilocr_backend.config import Settings
s = Settings()
print(f'Environment: {s.environment}')
print(f'Debug: {s.debug}')
"
```

## Observability

**Q: Where are metrics exposed?**

`/v1/metrics` endpoint (Prometheus format).

**Q: How do I enable tracing?**

Set `TAMILOCR_OTEL_ENABLED=true` and provide an OTLP endpoint.

**Q: How do I change log level?**

Set `TAMILOCR_LOG_LEVEL=DEBUG` in `.env` and restart.

## Storage

**Q: How do I check storage usage?**

```bash
du -sh /app/data/storage/
```

**Q: How do I clean up temporary files?**

```bash
docker compose exec api rm -rf /tmp/ocr/*
```

## Workers

**Q: How do I check worker status?**

```bash
docker compose exec worker celery -A tamilocr_backend.workers.celery_app status
```

**Q: How do I check queued tasks?**

```bash
docker compose exec worker celery -A tamilocr_backend.workers.celery_app inspect reserved
```

**Q: How do I purge all tasks?**

```bash
docker compose exec worker celery -A tamilocr_backend.workers.celery_app purge -f
```

## Security

**Q: How do I rotate the secret key?**

1. Generate new key: `python -c "import secrets; print(secrets.token_urlsafe(64))"`
2. Update `TAMILOCR_SECRET_KEY` in `.env`
3. Restart API: `docker compose restart api`
4. All existing JWT tokens are invalidated.

**Q: How do I update database credentials?**

1. Update password in PostgreSQL
2. Update `TAMILOCR_DATABASE_URL` in `.env`
3. Restart all services: `docker compose up -d`
