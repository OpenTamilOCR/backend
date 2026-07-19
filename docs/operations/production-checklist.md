# Production Checklist

## Pre-Deployment

### Configuration
- [ ] `TAMILOCR_SECRET_KEY` is not a default value
- [ ] `TAMILOCR_DEBUG=false`
- [ ] `TAMILOCR_ENVIRONMENT=production`
- [ ] `TAMILOCR_API_CORS_ORIGINS` has no wildcard `*`
- [ ] `TAMILOCR_DATABASE_URL` uses strong credentials
- [ ] `TAMILOCR_REDIS_URL` uses strong credentials (if password-auth)
- [ ] `.env` file has 0600 permissions

### Database
- [ ] Migrations are up to date: `alembic upgrade head`
- [ ] Connection pooling configured correctly
- [ ] SSL mode is `require` or `verify-full`
- [ ] Backups configured and tested
- [ ] Connection limits set in PostgreSQL

### Docker
- [ ] Docker images built and tagged
- [ ] `docker-compose.yml` resource limits set
- [ ] Non-root user in Dockerfile
- [ ] Health checks configured
- [ ] Logging driver configured (local with rotation)

### Network
- [ ] API behind reverse proxy (nginx / Cloudflare)
- [ ] TLS/SSL certificates installed and valid
- [ ] Firewall restricts port 8000 to proxy only
- [ ] PostgreSQL port not exposed (internal network only)
- [ ] Redis port not exposed (internal network only)

### Monitoring
- [ ] Prometheus scraping `/v1/metrics`
- [ ] Health checks configured in orchestrator
- [ ] Alert rules deployed
- [ ] Log aggregation configured
- [ ] Dashboard created

### Security
- [ ] JWT signing key is strong
- [ ] Rate limiting enabled
- [ ] Security headers verified
- [ ] Metrics endpoint protected from public access
- [ ] Admin endpoints require authentication

## Post-Deployment

### Verification
- [ ] `/v1/health` returns `healthy`
- [ ] `/v1/ready` returns `ready`
- [ ] `/v1/live` returns `alive`
- [ ] API responds to authenticated requests
- [ ] OCR processing works end-to-end
- [ ] Workers process tasks
- [ ] Beat schedules tasks
- [ ] Prometheus metrics are being collected
- [ ] Logs are being emitted to stdout

### Performance
- [ ] Response times within baseline
- [ ] Database connections stable
- [ ] No error rate spike
- [ ] Memory usage stable
- [ ] CPU usage within limits

## Daily Operations

- [ ] Check health endpoint
- [ ] Review error logs
- [ ] Verify backup completion
- [ ] Check disk usage
- [ ] Review resource usage

## Weekly Operations

- [ ] Review slow queries
- [ ] Check for expired JWT tokens cleanup
- [ ] Verify alerting rules
- [ ] Review OCR quality metrics

## Monthly Operations

- [ ] Certificate renewal check
- [ ] Backup restore test
- [ ] Dependency security audit
- [ ] Log retention cleanup
- [ ] Performance review
