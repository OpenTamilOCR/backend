# First Server Setup Guide

## Prerequisites

- DigitalOcean account (or any Ubuntu 24.04 LTS VPS provider)
- Domain name with DNS managed by Cloudflare
- SSH key pair

## Step 1: Create DigitalOcean Droplet

| Setting | Value |
|---------|-------|
| Distribution | Ubuntu 24.04 LTS |
| Plan | Basic, 4GB RAM, 2 vCPUs ($24/month) |
| SSD | 80GB |
| Region | Closest to your users (e.g., BLR, FRA, NYC) |
| Authentication | SSH key only (no password) |
| Backups | Enable ($2/month extra) |
| VPC | Default |
| Monitoring | Enable |

### Resource Recommendations

| Deployment Scale | RAM | CPUs | Storage | Estimated Cost |
|-----------------|-----|------|---------|---------------|
| Small / Staging | 2GB | 1 vCPU | 50GB | $12/mo |
| **Medium (recommended)** | **4GB** | **2 vCPUs** | **80GB** | **$24/mo** |
| Large | 8GB | 4 vCPUs | 160GB | $48/mo |
| High-traffic | 16GB | 6 vCPUs | 320GB | $96/mo |

## Step 2: Configure DNS (Cloudflare)

| Record | Type | Value | Proxy |
|--------|------|-------|-------|
| `api.tamilocr.org` | A | `<droplet-ip>` | Proxied (orange cloud) |
| `app.tamilocr.org` | A | (frontend) | Proxied (orange cloud) |

### SSL/TLS Settings
- **SSL mode**: Full (Strict)
- **Minimum TLS version**: 1.3
- **Always Use HTTPS**: On
- **Automatic HTTPS Rewrites**: On

## Step 3: Run Setup Script

```bash
# Copy setup script to server
scp scripts/setup-server.sh root@<server-ip>:~

# SSH into server
ssh root@<server-ip>

# Run setup (takes 3-5 minutes)
chmod +x setup-server.sh
./setup-server.sh
```

The script performs:
1. System package updates
2. Installs Docker + Docker Compose Plugin
3. Configures UFW firewall (SSH, HTTP, HTTPS only)
4. Hardens SSH (key-only, no passwords, rate-limited)
5. Installs and configures Fail2Ban
6. Sets up unattended security upgrades
7. Configures swap (2GB)
8. Creates tamilocr user
9. Creates filesystem layout (`/opt/tamilocr/`)
10. Sets Docker daemon options (log rotation, live-restore)
11. Configures kernel parameters

## Step 4: Copy Application Files

```bash
# From your local machine
rsync -avz \
  --exclude='.git' \
  --exclude='__pycache__' \
  --exclude='.venv' \
  --exclude='node_modules' \
  --exclude='.pytest_cache' \
  --exclude='.mypy_cache' \
  --exclude='.ruff_cache' \
  --exclude='htmlcov' \
  --exclude='.coverage' \
  ./ tamilocr@<server-ip>:/opt/tamilocr/
```

## Step 5: Configure Environment

```bash
ssh tamilocr@<server-ip>
cd /opt/tamilocr

# Interactive environment setup (prompts for values)
./scripts/seed-env.sh --output /opt/tamilocr/.env

# Or manually:
cp deploy/env/.env.production.example .env
nano .env
```

### Required Variables

| Variable | Source |
|----------|--------|
| `TAMILOCR_DATABASE_URL` | Supabase > Settings > Database > Connection string |
| `TAMILOCR_SECRET_KEY` | `./scripts/gen-secrets.sh` |
| `TAMILOCR_API_CORS_ORIGINS` | Your frontend domain(s) |

## Step 6: Deploy

```bash
./scripts/deploy.sh
```

## Step 7: Verify

```bash
./scripts/verify.sh

# You should see:
#   All verifications passed
```

## Post-Setup Security Checklist

- [ ] SSH key-only authentication confirmed
- [ ] Root password login disabled
- [ ] UFW firewall active (SSH, HTTP, HTTPS only)
- [ ] Fail2Ban running and monitoring SSH
- [ ] Automatic security updates enabled
- [ ] Docker running with live-restore
- [ ] Secrets never committed to git
- [ ] `.env` file permissions: `600`
- [ ] Cloudflare proxy enabled (orange cloud)
- [ ] SSL mode: Full (Strict)
- [ ] Regular backup schedule configured
