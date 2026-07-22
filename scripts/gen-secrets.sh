#!/usr/bin/env bash
# =============================================================================
# TamilOCR Backend - Production Secret Generation Script
# =============================================================================
# Generates cryptographically secure secrets for the TamilOCR deployment.
# Run this ONCE when setting up the production environment.
#
# Usage:
#   ./scripts/gen-secrets.sh [--output .env]
#
# Options:
#   --output  Output file (default: print to stdout)
# =============================================================================
set -euo pipefail

OUTPUT_FILE=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --output) OUTPUT_FILE="$2"; shift 2 ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

echo "=== TamilOCR Secret Generation ==="
echo ""

# --- Generate secrets ---
SECRET_KEY="$(python3 -c "import secrets; print(secrets.token_urlsafe(64))")"
JWT_SECRET="$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")"
ADMIN_PASSWORD="$(python3 -c "
import secrets, string
alphabet = string.ascii_letters + string.digits + '!@#\$%^&*'
print(''.join(secrets.choice(alphabet) for _ in range(24)))
")"

# --- Database password (for self-hosted, not Supabase) ---
DB_PASSWORD="$(python3 -c "
import secrets, string
alphabet = string.ascii_letters + string.digits
print(''.join(secrets.choice(alphabet) for _ in range(32)))
")"

# --- Redis password (optional, for external Redis) ---
REDIS_PASSWORD="$(python3 -c "
import secrets, string
alphabet = string.ascii_letters + string.digits
print(''.join(secrets.choice(alphabet) for _ in range(32)))
")"

OUTPUT="\
# =============================================================================
# TamilOCR Production Secrets
# =============================================================================
# Generated: $(date -u '+%Y-%m-%d %H:%M:%S UTC')
# WARNING: Keep this file secure and never commit it to version control.
# =============================================================================
#
# TAMILOCR_SECRET_KEY: FastAPI/JWT signing key
# =============================================================================

TAMILOCR_SECRET_KEY=${SECRET_KEY}

# Storage keys (for S3 / R2):
# TAMILOCR_STORAGE_S3_ACCESS_KEY_ID=<from-cloudflare>
# TAMILOCR_STORAGE_S3_SECRET_ACCESS_KEY=<from-cloudflare>

# Redis password (for external Redis like Upstash):
# TAMILOCR_REDIS_PASSWORD=${REDIS_PASSWORD}

# Database password (for self-hosted PostgreSQL):
# TAMILOCR_DATABASE_PASSWORD=${DB_PASSWORD}
"

if [[ -n "${OUTPUT_FILE}" ]]; then
    echo "${OUTPUT}" > "${OUTPUT_FILE}"
    chmod 600 "${OUTPUT_FILE}"
    echo "Secrets written to ${OUTPUT_FILE} (permissions: 600)"
else
    echo "${OUTPUT}"
fi

echo ""
echo "=== Secret Generation Complete ==="
echo ""
echo "Add these secrets to your .env file:"
echo "  TAMILOCR_SECRET_KEY=${SECRET_KEY}"
echo ""
echo "Secret Management Guide:"
echo "  1. Store a backup of these secrets in a password manager"
echo "     (1Password, Bitwarden, or encrypted GPG file)."
echo "  2. For team access, use 'gpg --symmetric --cipher-algo AES256 secrets.gpg'."
echo "  3. Rotate secrets every 90 days."
echo "  4. If using Cloudflare R2, add S3 keys to .env as well."
echo "  5. NEVER commit .env or secrets files to version control."
