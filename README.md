s# TamilOCR Backend

Backend services for the TamilOCR ecosystem — OCR, model management, benchmarking, and dataset management for Tamil text recognition.

## Quick Start

```bash
# Install dependencies
pip install -e ".[dev]"

# Set up environment
cp .env.example .env

# Run database migrations
alembic upgrade head

# Start the development server
make dev
```

## Docker

```bash
# Start all services (API, worker, PostgreSQL, Redis)
docker compose up -d

# Run migrations
docker compose exec api alembic upgrade head

# View logs
docker compose logs -f api worker
```

## Configuration

All config is via environment variables prefixed with `TAMILOCR_`. See `.env.example` for all options.

| Variable | Default | Description |
|---|---|---|
| `TAMILOCR_DATABASE_URL` | `postgresql+asyncpg://...` | Database connection |
| `TAMILOCR_REDIS_URL` | `redis://localhost:6379/0` | Redis for caching |
| `TAMILOCR_CELERY_BROKER_URL` | `redis://localhost:6379/1` | Celery broker |
| `TAMILOCR_SECRET_KEY` | `change-me` | JWT signing key |
| `TAMILOCR_RATE_LIMIT_ENABLED` | `true` | Enable rate limiting |
| `TAMILOCR_STORAGE_BACKEND` | `local` | `local` or `s3` |

## Project Structure

```
src/tamilocr_backend/
├── api/           # FastAPI layer — routes, middleware, error handlers
├── application/   # Use cases / service layer
├── config/        # Settings, constants
├── domain/        # Business entities, value objects
├── infrastructure/# DB, cache, logging, repositories
├── security/      # JWT, password hashing, rate limiting
├── shared/        # Exceptions, utilities
└── workers/       # Celery tasks (OCR, benchmark)
```

**Architecture**: Clean Architecture with 4 layers — API → Application → Domain → Infrastructure. Dependencies point inward.

## API

OpenAPI docs available at `/docs` in development mode.

### Authentication
- `POST /v1/auth/register` — Create account
- `POST /v1/auth/login` — Get tokens
- `POST /v1/auth/refresh` — Refresh access token
- `POST /v1/auth/logout` — Invalidate refresh
- `GET /v1/auth/me` — Current user info

### Users
- `GET /v1/users/me` — Get profile
- `PUT /v1/users/me` — Update profile
- `POST /v1/users/me/password` — Change password
- `GET /v1/users` — Admin: list users
- `GET /v1/users/{id}` — Admin: get user
- `POST /v1/users/{id}/deactivate` — Admin: deactivate user

### OCR
- `POST /v1/ocr/recognize` — Sync OCR recognition
- `POST /v1/ocr/jobs` — Create async OCR job

### Datasets
- `GET /v1/datasets` — List datasets (paginated)
- `POST /v1/datasets` — Create dataset
- `GET /v1/datasets/{id}` — Get dataset
- `PUT /v1/datasets/{id}` — Update dataset
- `GET /v1/datasets/{id}/versions` — List versions

### Models
- `GET /v1/models` — List models (paginated)
- `POST /v1/models` — Create model
- `GET /v1/models/{id}` — Get model
- `PUT /v1/models/{id}` — Update model
- `GET /v1/models/{id}/versions` — List versions

### Benchmarks
- `GET /v1/benchmarks/results` — List results (paginated)
- `GET /v1/benchmarks/runs/{id}` — Get run
- `GET /v1/benchmarks/leaderboard` — Get leaderboard

### Jobs
- `GET /v1/jobs` — List my jobs (paginated)
- `GET /v1/jobs/{id}` — Get job status

### Admin
- `GET /v1/admin/system/health` — System health
- `GET /v1/admin/system/config` — System config

### Health
- `GET /v1/health` — Health check (DB, Redis)
- `GET /v1/ready` — Readiness probe
- `GET /v1/live` — Liveness probe
- `GET /v1/metrics` — Prometheus metrics

## Testing

```bash
# Run all tests
make test

# Run specific test groups
make test-unit
make test-api

# Run with coverage
make test-cov
```

Tests use SQLite in-memory for isolation — no external dependencies needed.

## Infrastructure

- **Rate Limiting**: Sliding window per-IP/user (configurable via `TAMILOCR_RATE_LIMIT_*`)
- **CORS**: Configurable origins via `TAMILOCR_API_CORS_ORIGINS`
- **Middleware**: Request ID, logging, security headers, payload size limit
- **OpenTelemetry**: Optional distributed tracing (enable via `TAMILOCR_OTEL_ENABLED`)
- **Prometheus**: Metrics at `/v1/metrics`

## Workers

```bash
# Start Celery worker
celery -A tamilocr_backend.workers.celery_app worker --loglevel=INFO

# Start beat scheduler
celery -A tamilocr_backend.workers.celery_app beat --loglevel=INFO
```

Task queues: `ocr` (OCR processing), `benchmark` (model evaluation).

## CI/CD Status

| Check | Status | Description |
|---|---|---|
| **Lint** | :white_check_mark: | ruff format + check, mypy strict |
| **Test** | :white_check_mark: | pytest with 75% coverage gate, PostgreSQL + Redis |
| **Docker** | :white_check_mark: | Build validation, compose check, GHCR push on main |
| **Security** | :white_check_mark: | pip-audit, Trivy container scan, CodeQL, TruffleHog secrets |
| **Migration** | :white_check_mark: | `alembic check`, upgrade + downgrade test |
| **Dependabot** | :white_check_mark: | Weekly pip + GitHub Actions updates |

Workflows: `.github/workflows/ci.yml`, `.github/workflows/security.yml`, `.github/workflows/release.yml`

## Release

```bash
# Bump version
echo "X.Y.Z" > VERSION
# Update version in pyproject.toml

# Tag and push
git add VERSION pyproject.toml CHANGELOG.md
git commit -m "chore: bump version to X.Y.Z"
git tag vX.Y.Z
git push && git push --tags
```

GitHub Actions builds Docker images and creates a Release automatically.

## License

Apache-2.0
