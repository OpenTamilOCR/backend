# Environment Configuration Guide

## Variable Reference

### Application (`TAMILOCR_ENVIRONMENT`)

**Required**: No (default: `development`)

Controls runtime behavior:
- `production`: Enables production validators, disables debug endpoints, enforces security
- `staging`: Pre-production, similar to production but allows some flexibility
- `development`: Local development, enables debug endpoints, CORS wildcard allowed

### Database (`TAMILOCR_DATABASE_URL`)

**Required**: Yes

**Supabase Connection String Format**:
```
postgresql+asyncpg://<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:6543/postgres
```

**Notes**:
- Port `6543`: Supavisor connection pooler (recommended for serverless/connection-limited)
- Port `5432`: Direct PostgreSQL connection
- Extension `+asyncpg` is required for SQLAlchemy async support
- SSL is enforced by Supabase (set `TAMILOCR_DATABASE_SSL_MODE=require`)

**Pool Sizing (Supabase)**:

| Supabase Plan | Max Connections | Recommended Pool | Max Overflow |
|--------------|----------------|-----------------|-------------|
| Free | 15 | 5 | 3 |
| Pro ($25/mo) | 60 | 20 | 10 |
| Team ($599/mo) | 160 | 40 | 20 |

### Redis (`TAMILOCR_REDIS_URL`)

**Required**: Yes

**Docker Compose default**: `redis://redis:6379/0`

**External Redis (Upstash/RedisLabs)**:
```
rediss://default:<password>@<region>-<key>.upstash.io:6379
```

Notes:
- Use `rediss://` (SSL) for external Redis
- Redis serves as: Celery broker (DB 1), Celery result backend (DB 2), cache (DB 0)
- Each database is isolated within the same Redis instance

### Celery

**Broker URL**: `TAMILOCR_CELERY_BROKER_URL` (default: `redis://redis:6379/1`)
**Result Backend**: `TAMILOCR_CELERY_RESULT_BACKEND_URL` (default: `redis://redis:6379/2`)

**Worker Concurrency**: Set to `CPU_COUNT * 2 + 1` for CPU-bound tasks.

| CPU Cores | Recommended Concurrency |
|-----------|----------------------|
| 1 | 2 |
| 2 | 4 |
| 4 | 8 |

### Security

**`TAMILOCR_SECRET_KEY`** [REQUIRED]

Generate: `python -c "import secrets; print(secrets.token_urlsafe(64))"`

Minimum 32 bytes (256 bits). Used for:
- JWT token signing
- Session encryption
- CSRF tokens

**`TAMILOCR_JWT_EXPIRATION_MINUTES`** (default: 30 in production)

Shorter is better. Recommended: 15-30 minutes for API tokens.

**`TAMILOCR_JWT_REFRESH_EXPIRATION_DAYS`** (default: 7 in production)

Recommended: 7 days. Maximum: 30 days.

### Storage

**`TAMILOCR_STORAGE_BACKEND`**: `local` | `s3`

Local storage path: `TAMILOCR_STORAGE_LOCAL_PATH` (default: `/app/data/storage`)

**Migrating from Local to R2/S3**:
```bash
# 1. Add S3 variables to .env
TAMILOCR_STORAGE_S3_ENDPOINT_URL=https://<account>.r2.cloudflarestorage.com
TAMILOCR_STORAGE_S3_ACCESS_KEY_ID=<key>
TAMILOCR_STORAGE_S3_SECRET_ACCESS_KEY=<secret>
TAMILOCR_STORAGE_S3_REGION=us-east-1
TAMILOCR_STORAGE_S3_BUCKET=tamilocr

# 2. Change backend
TAMILOCR_STORAGE_BACKEND=s3

# 3. Restart
docker compose up -d
```

### Rate Limiting

| Variable | Default | Description |
|----------|---------|-------------|
| `TAMILOCR_RATE_LIMIT_ENABLED` | `true` | Enable/disable rate limiting |
| `TAMILOCR_RATE_LIMIT_DEFAULT` | `60` | Max requests per window |
| `TAMILOCR_RATE_LIMIT_WINDOW_SECONDS` | `60` | Window duration |

For Cloudflare-proxied deployments:
- Cloudflare WAF handles DDoS-level rate limiting
- Application-level rate limiting handles API abuse within normal traffic

### OpenTelemetry

**Default**: Disabled (`TAMILOCR_OTEL_ENABLED=false`)

To enable:
```env
TAMILOCR_OTEL_ENABLED=true
TAMILOCR_OTEL_SERVICE_NAME=tamilocr-backend
TAMILOCR_OTEL_EXPORTER_OTLP_ENDPOINT=http://<otel-collector>:4317
```

### Resource Limits

Docker Compose resource limits for production:

| Service | Memory | CPU | 
|---------|--------|-----|
| api | 1G | 1.0 |
| worker | 2G | 2.0 |
| beat | 256M | 0.5 |
| redis | 256M | 0.5 |

Adjust based on traffic patterns and droplet size.

## Production Validation Checklist

- [ ] `TAMILOCR_ENVIRONMENT=production`
- [ ] `TAMILOCR_DEBUG=false`
- [ ] `TAMILOCR_SECRET_KEY` is a strong random value (not a placeholder)
- [ ] `TAMILOCR_DATABASE_URL` uses Supabase connection string
- [ ] `TAMILOCR_DATABASE_SSL_MODE=require`
- [ ] `TAMILOCR_API_CORS_ORIGINS` contains only real domains (no wildcards)
- [ ] `TAMILOCR_REDIS_URL` points to the correct Redis instance
- [ ] Pool sizes respect Supabase connection limits
- [ ] `.env` file permissions are `600`
- [ ] Secrets are backed up in a password manager
