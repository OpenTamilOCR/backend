# Operations Handover Guide

## Overview

This document is for the operations team taking over management of the TamilOCR production deployment.

## System Architecture

```
Cloudflare           DNS, CDN, WAF, SSL termination, rate limiting
├─ api.tamilocr.org  A record → DigitalOcean droplet IP (proxied)
└─ app.tamilocr.org  A record → (frontend hosting)

DigitalOcean         Ubuntu 24.04 LTS droplet
├─ Caddy             Reverse proxy, HTTPS (Let's Encrypt), port 80/443
├─ API               FastAPI (uvicorn, 4 workers), port 8000
├─ Worker            Celery worker (2 processes)
├─ Beat              Celery beat (periodic tasks)
└─ Redis             Redis 7 (cache, broker, result backend)

Supabase             Managed PostgreSQL
└─ tamilocr          Database (connection pool via Supavisor port 6543)
```

## Access

### SSH

```bash
# Connect to production server
ssh tamilocr@<production-ip>

# If using SSH config
ssh tamilocr-prod
```

**SSH Config** (`~/.ssh/config`):
```
Host tamilocr-prod
    HostName <production-ip>
    User tamilocr
    IdentityFile ~/.ssh/tamilocr_prod_ed25519
    Port 22
```

### Docker

```bash
# Check all services
docker compose ps

# View logs
docker compose logs -f --tail=100

# Restart a service
docker compose restart api

# Execute command in container
docker compose exec api alembic current
docker compose exec worker celery -A tamilocr_backend.workers.celery_app status
docker compose exec redis redis-cli ping
```

### Supabase

- **URL**: https://supabase.com/dashboard/project/<project-ref>
- **Access**: Supabase team members with appropriate roles
- **SQL Editor**: Run queries directly from Supabase dashboard
- **Logs**: Query logs, API logs, database logs via Supabase dashboard

### Cloudflare

- **Dashboard**: https://dash.cloudflare.com
- **Domain**: tamilocr.org
- **DNS records**: Manage via Cloudflare dashboard
- **WAF rules**: Custom rules in Security → WAF
- **Caching**: Rules in Rules → Page Rules / Cache Rules

## Credential Management

| Secret | Location | Rotation |
|--------|----------|----------|
| Supabase DB password | Supabase dashboard, .env | Every 90 days |
| TAMILOCR_SECRET_KEY | .env, password manager | Every 90 days |
| SSH keys | ~/.ssh/, DigitalOcean console | On staff change |
| Cloudflare API token | Cloudflare dashboard | Every 90 days |
| Docker Hub (if used) | Docker Hub | Every 180 days |

## Monitoring

### Health Endpoints

| Endpoint | Purpose | Expected Response |
|----------|---------|------------------|
| `/v1/live` | Liveness (is API alive?) | `{"status": "alive", ...}` |
| `/v1/ready` | Readiness (dependencies ready?) | `{"status": "ready", ...}` |
| `/v1/health` | Full health (all components) | `{"status": "healthy", ...}` |
| `/v1/metrics` | Prometheus metrics | Prometheus text format |

### Key Metrics to Watch

- **HTTP 5xx rate**: Above 1% requires investigation
- **OCR job failures**: Above 5% of total OCR jobs
- **Queue depth**: Growing backlog indicates worker saturation
- **Database pool usage**: Sustained near 100% requires pool size increase

### Logs

```bash
# API logs
docker compose logs api --tail=50 -f

# Worker logs
docker compose logs worker --tail=50 -f

# All services
docker compose logs --tail=50 -f

# Caddy access logs
tail -f /var/log/caddy/tamilocr-access.log

# System logs
journalctl -u docker -f
```

## Backup & Restore

### Automatic Backups

- **Database**: Manual (pg_dump) via `scripts/backup.sh`
- **Redis**: RDB snapshot via `scripts/backup.sh`
- **Storage**: Tar archive via `scripts/backup.sh`
- **Configuration**: Git repository + `scripts/backup.sh`
- **Supabase**: Automatic daily backups in Supabase dashboard

### Supabase Backups

Supabase provides:
- **Daily backups**: Automatic, stored for 7 days (Pro) or 30 days (Team)
- **Point-in-time recovery**: Available on Pro plan and above
- **Manual backups**: Can be triggered from Supabase dashboard

### Restore

```bash
# Full restore from backup
./scripts/restore.sh --backup-dir /opt/tamilocr/data/backups/20240101_120000
```

## Incident Response

1. **Acknowledge**: Check if you can SSH in and access logs
2. **Assess**: Is it API, database, worker, or infrastructure?
3. **Contain**: Restart service, scale up, or redirect traffic
4. **Resolve**: Apply fix, restore from backup, or roll back
5. **Review**: Post-mortem with RCA

See `docs/operations/incident-response.md` for detailed procedures.

## On-Call Procedures

### Daily
- [ ] Verify `/v1/health` returns `healthy`
- [ ] Check logs for errors
- [ ] Monitor queue depth

### Weekly
- [ ] Review disk usage
- [ ] Check backup completion
- [ ] Review error rates

### Monthly
- [ ] Rotate secrets
- [ ] Review Cloudflare WAF rules
- [ ] Check for dependency updates
- [ ] Review cost optimization opportunities

## Useful Commands

```bash
# Full health check with formatted output
curl -s http://localhost:8000/v1/health | python3 -m json.tool

# Quick health summary
curl -s localhost:8000/v1/ready | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['status'])"

# Test OCR (if curl to the API directly)
curl -X POST -F "file=@test.png" http://localhost:8000/v1/ocr

# Check Celery worker status
docker compose exec worker celery -A tamilocr_backend.workers.celery_app status

# Inspect Celery queue
docker compose exec worker celery -A tamilocr_backend.workers.celery_app inspect active
docker compose exec worker celery -A tamilocr_backend.workers.celery_app inspect reserved
docker compose exec worker celery -A tamilocr_backend.workers.celery_app inspect scheduled

# Redis monitoring
docker compose exec redis redis-cli INFO stats
docker compose exec redis redis-cli INFO memory
docker compose exec redis redis-cli MONITOR

# Disk usage
df -h /opt/tamilocr
du -sh /opt/tamilocr/data/

# Docker cleanup
docker system df
docker image prune -f --filter "until=24h"
```
