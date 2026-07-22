# Production Deployment Guide

This directory contains everything needed to deploy TamilOCR Backend to production.

## Infrastructure Stack

```
Internet Users
        |
        v
Cloudflare (DNS, SSL, CDN, WAF, Rate Limiting)
        |
        v
Caddy Reverse Proxy (HTTPS termination, compression, security headers)
        |
        v
DigitalOcean Ubuntu 24.04 LTS
        |
  +-----+---------+--------+
  |     |         |        |
  v     v         v        v
API  Worker    Beat     Redis
  |
  v
Supabase PostgreSQL (managed)
```

## Quick Start

```bash
# 1. Provision a DigitalOcean droplet (Ubuntu 24.04, 4GB RAM, 2 CPUs)
# 2. Point your domain's DNS A record to the droplet IP (Cloudflare proxied)

# 3. SSH into the droplet and run initial setup
ssh root@<your-droplet-ip>
./scripts/setup-server.sh

# 4. Copy project files to the server
rsync -avz --exclude='.git' --exclude='__pycache__' ./ tamilocr@<server>:/opt/tamilocr/

# 5. Create .env file with production values
cd /opt/tamilocr
cp deploy/env/.env.production.example .env
# Edit .env with your Supabase URL, domain, secrets, etc.

# 6. Deploy
./scripts/deploy.sh

# 7. Verify
./scripts/verify.sh
```

## Documents

| Document | Description |
|----------|-------------|
| [Server Setup](server-setup.md) | First-time Ubuntu 24.04 server provisioning |
| [Deployment Guide](deployment-guide.md) | Full deployment process, environments, migrations |
| [Environment Guide](environment-guide.md) | All environment variables explained |
| [Operations Handover](operations-handover.md) | For handing over to an operations team |
| [Troubleshooting](troubleshooting.md) | Common deployment issues and fixes |
| [Production FAQ](faq.md) | Frequently asked questions about production deployment |

## Key Files

| File | Purpose |
|------|---------|
| `deploy/env/.env.production.example` | Template environment file |
| `deploy/caddy/Caddyfile.production` | Caddy reverse proxy configuration |
| `deploy/compose/docker-compose.production.yml` | Docker Compose production overrides |
| `scripts/deploy.sh` | Production deployment script |
| `scripts/rollback.sh` | Rollback to previous version |
| `scripts/backup.sh` | Backup all data |
| `scripts/restore.sh` | Restore from backup |
| `scripts/healthcheck.sh` | Health check for monitoring |
| `scripts/verify.sh` | Comprehensive post-deployment verification |
| `scripts/setup-server.sh` | First server setup (Docker, firewall, etc.) |
| `scripts/gen-secrets.sh` | Generate production secrets |
| `scripts/seed-env.sh` | Interactive environment file creation |

## Architecture Decisions

### Reverse Proxy: Caddy
- **Automatic HTTPS**: Let's Encrypt certificates are provisioned and renewed automatically.
- **Simpler configuration**: Single `Caddyfile` vs complex Nginx config.
- **Lower resource footprint**: ~20MB memory vs ~50MB for Nginx.
- **HTTP/3 support**: Built-in, no extra configuration.
- **Docker-native**: Works seamlessly with Docker Compose.

### Database: Supabase PostgreSQL
- **Managed PostgreSQL**: No manual replication, backups, or failover.
- **Connection pooling**: Built-in Supavisor pooler at port 6543.
- **SSL required**: Enforced by `TAMILOCR_DATABASE_SSL_MODE=require`.

### Redis: Docker container
- **Single-server deployment**: Bundled Redis container is sufficient.
- **Persistence**: RDB snapshots with AOF for durability.
- **Future**: Can be replaced with Upstash/RedisLabs for high availability.

### Storage: Local (with migration path)
- **Initial**: Local storage on the Docker volume.
- **Upgrade path**: Switch to Cloudflare R2 / S3 by changing environment variables.
- **No code changes required**: Storage abstraction is already in place.
