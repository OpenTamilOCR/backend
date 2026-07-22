# Production FAQ

## Deployment

### Q: What is the minimum server requirement?

4GB RAM, 2 vCPUs, 80GB SSD. This runs API (4 workers), Celery worker (2 processes), Celery beat, and Redis comfortably. See `docs/deploy/server-setup.md` for scaling guidelines.

### Q: How long does the first deployment take?

15-30 minutes including:
- Server provisioning (5 min)
- Setup script (3-5 min)
- File sync (1-2 min)
- Docker build (5-10 min)
- Database migration (1-2 min)

### Q: Can I deploy without Docker?

Not recommended. The application is designed for Docker deployment. All dependencies (Tesseract OCR, Python packages, Redis) are managed through the Docker image.

### Q: How do I update the application?

```bash
# Pull latest code
git pull origin main

# Redeploy (builds new images if needed)
./scripts/deploy.sh
```

## Database

### Q: Why Supabase PostgreSQL and not a self-hosted database?

Supabase provides:
- Managed PostgreSQL (no replication, failover, backup management)
- Built-in connection pooling via Supavisor
- Automatic daily backups
- Point-in-time recovery (Pro plan)
- SQL editor and dashboard

### Q: Can I use a different PostgreSQL provider?

Yes. The application uses standard PostgreSQL with SQLAlchemy. Any provider that supports PostgreSQL works: Neon, AWS RDS, Google Cloud SQL, or self-hosted.

Change only the `TAMILOCR_DATABASE_URL` and `TAMILOCR_DATABASE_SSL_MODE`.

### Q: What happens if the database migration fails?

The API container will fail to start (migrations are in the entrypoint). You can:
1. Check the logs: `docker compose logs api`
2. Run migration manually: `docker compose run --rm api alembic upgrade head`
3. Roll back: `docker compose run --rm api alembic downgrade -1`
4. If needed, mark migration as applied: `alembic stamp <revision-hash>`

## Reverse Proxy

### Q: Why Caddy instead of Nginx?

| Factor | Caddy | Nginx |
|--------|-------|-------|
| HTTPS | Automatic (Let's Encrypt) | Manual certbot/acme.sh |
| Configuration | Simple Caddyfile | Complex nginx.conf |
| Memory | ~20MB | ~50MB+ |
| HTTP/3 | Built-in | Requires extra module |
| Docker integration | Native | Manual networking |
| Auto-renewal | Built-in | Certbot/cron job |

For a single-server deployment with automatic HTTPS, Caddy is the better choice. The architecture is also compatible with Nginx (swap the `Caddyfile` for an `nginx.conf`).

### Q: Is it possible to use Nginx instead?

Yes. Replace `deploy/caddy/Caddyfile.production` with an Nginx configuration. The architecture is reverse-proxy-agnostic.

## SSL/TLS

### Q: How does HTTPS work?

1. Cloudflare (proxy mode) provides the first TLS layer
2. Caddy provides end-to-end encryption with Let's Encrypt certificates
3. Internal Redis communication is unencrypted (Docker internal network)
4. Database communication uses SSL (Supabase requires it)

### Q: What if Cloudflare is not used?

Caddy automatically provisions Let's Encrypt certificates. Set your domain's DNS A record to the server IP (not proxied) and Caddy handles the rest.

## Monitoring

### Q: What monitoring tools are recommended?

- **Uptime monitoring**: Uptime Kuma, BetterUptime, or Checkly
- **Metrics**: Prometheus + Grafana (self-hosted or Grafana Cloud)
- **Logs**: Loki + Grafana, or Axiom/Datadog
- **Database**: Supabase dashboard (built-in)
- **Infrastructure**: DigitalOcean monitoring (built-in)

### Q: How are errors tracked?

1. Application logs (JSON, structured via structlog)
2. Health endpoints (real-time status)
3. Prometheus metrics (error rates, latency)
4. OpenTelemetry (distributed tracing, optional)

## Security

### Q: Is the `.env` file secure on the server?

- Permissions: `chmod 600 .env` (owner read/write only)
- Docker secrets: Consider Docker Swarm secrets for multi-server
- Encryption: Consider `gpg` for encrypted backups

### Q: How often should secrets be rotated?

| Secret | Rotation Period |
|--------|----------------|
| TAMILOCR_SECRET_KEY | Every 90 days |
| Supabase DB password | Every 90 days |
| SSH keys | On staff departure |
| Cloudflare API tokens | Every 90 days |

### Q: Is Fail2Ban needed with Cloudflare WAF?

Yes. Fail2Ban protects SSH (which Cloudflare doesn't proxy) and provides defense-in-depth for HTTP.

## Storage

### Q: Can I use Cloudflare R2 instead of local storage?

Yes. Change these in `.env`:
```env
TAMILOCR_STORAGE_BACKEND=s3
TAMILOCR_STORAGE_S3_ENDPOINT_URL=https://<account>.r2.cloudflarestorage.com
TAMILOCR_STORAGE_S3_ACCESS_KEY_ID=<key>
TAMILOCR_STORAGE_S3_SECRET_ACCESS_KEY=<secret>
TAMILOCR_STORAGE_S3_BUCKET=tamilocr
```

No code changes required. The storage abstraction handles both local and S3-compatible backends.

### Q: What happens to existing files when switching from local to S3?

Existing files in local storage will not be automatically migrated. You need to:
1. Copy existing files to S3/R2 before switching
2. Or keep local storage active until migration is complete
3. Use the backup/restore process for migration

## Workers

### Q: What happens if a worker crashes?

Docker's `restart: unless-stopped` policy restarts it automatically. If it crashes repeatedly, check `docker compose logs worker` for errors.

### Q: How do I monitor Celery queue depth?

```bash
# Check queue length directly in Redis
docker compose exec redis redis-cli LLEN celery

# Or via the health endpoint (which reports queue depth)
curl -s localhost:8000/v1/health | python3 -c "import sys,json; print(json.load(sys.stdin).get('celery_worker',''))"
```

The `queue_depth` Prometheus metric also tracks this.

## Scaling

### Q: Can I run multiple API replicas?

Yes. The migration lock in `docker-entrypoint.sh` prevents concurrent migrations. Scale with:
```bash
docker compose up -d --scale api=3 --no-recreate
```

The Caddy reverse proxy load-balances across replicas automatically.

### Q: When should I move Redis to an external service?

- When running multiple servers
- When Redis requires high availability
- When memory usage exceeds server capacity
- Recommended: Upstash or Redis Cloud

### Q: Can I use Kubernetes?

The application is containerized and can run in Kubernetes. The migration locking mechanism (file-based) would need to be changed to a distributed lock (Redis-based). This is beyond the current scope.

## Backup

### Q: How do I verify backups?

```bash
# List available backups
ls -la /opt/tamilocr/data/backups/

# Restore to a test database for verification
./scripts/restore.sh --backup-dir /opt/tamilocr/data/backups/20240101_120000
```

### Q: How long are backups retained?

Local: 30 days (configurable in `scripts/backup.sh`)
Supabase: 7 days (Pro), 30 days (Team)

### Q: Should I offsite backup?

Yes. Recommended:
```bash
# Sync to Cloudflare R2 or S3
aws s3 sync /opt/tamilocr/data/backups/ s3://tamilocr-backups/
```

## Domain Changes

### Q: How do I change the API domain?

1. Update DNS record in Cloudflare
2. Update `TAMILOCR_API_CORS_ORIGINS` in `.env`
3. Update `deploy/caddy/Caddyfile.production` domain
4. Redeploy: `./scripts/deploy.sh`
5. Caddy automatically provisions new Let's Encrypt certificates

## Troubleshooting

### Q: I can't SSH into the server

1. Check if the server is running (DigitalOcean dashboard)
2. Verify the IP address hasn't changed
3. Check if UFW is blocking: `sudo ufw status` (via recovery console)
4. Check if SSH is running: `sudo systemctl status sshd`
5. Use DigitalOcean's Recovery Console

### Q: The API container keeps restarting

```bash
docker compose logs api --tail=50
```

Common causes:
- Database unreachable (wrong URL, IP not allowed, SSL issue)
- Migration failure (check alembic downgrade)
- Missing environment variable

### Q: Health check shows `degraded` after a fresh deployment

This is normal for the first 10-15 seconds. Services start asynchronously. Give them time to become healthy. If it persists:
1. Check each component via the health endpoint JSON response
2. Look for the failing component and check its logs
3. Restart the failing service
