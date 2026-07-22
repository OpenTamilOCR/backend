#!/usr/bin/env bash
# =============================================================================
# TamilOCR Backend - Environment Seed Script
# =============================================================================
# Creates a .env file from the production example, prompting for values.
# Run this ONCE during initial server setup.
#
# Usage:
#   ./scripts/seed-env.sh [--output /opt/tamilocr/.env]
#
# Options:
#   --output  Output file path (default: .env in current directory)
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${PROJECT_DIR}"

OUTPUT_FILE=".env"
EXAMPLE_FILE="deploy/env/.env.production.example"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --output) OUTPUT_FILE="$2"; shift 2 ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

if [[ ! -f "${EXAMPLE_FILE}" ]]; then
    echo "ERROR: Example file not found at ${EXAMPLE_FILE}"
    exit 1
fi

if [[ -f "${OUTPUT_FILE}" ]]; then
    echo "WARNING: ${OUTPUT_FILE} already exists."
    read -r -p "Overwrite? [y/N] " CONFIRM
    if [[ "${CONFIRM}" != "y" && "${CONFIRM}" != "Y" ]]; then
        echo "Aborted."
        exit 0
    fi
fi

echo "=== TamilOCR Environment Seed ==="
echo ""

# Generate secrets
SECRET_KEY="$(python3 -c "import secrets; print(secrets.token_urlsafe(64))")"

# Prompt for required values
echo "Enter your Supabase PostgreSQL connection string:"
echo "  Format: postgresql+asyncpg://project:password@aws-0-region.pooler.supabase.com:6543/postgres"
read -r -p "> " DATABASE_URL

echo "Enter your frontend URL for CORS (e.g., https://app.tamilocr.org):"
read -r -p "> " CORS_ORIGIN

echo "Enter your API domain (e.g., api.tamilocr.org):"
read -r -p "> " API_DOMAIN

# Copy template and substitute
cp "${EXAMPLE_FILE}" "${OUTPUT_FILE}"

# Use portable sed
sed_i() {
    if [[ "$(uname)" == "Darwin" ]]; then
        sed -i '' "$@"
    else
        sed -i "$@"
    fi
}

sed_i "s|postgresql+asyncpg://user:password@host:6543/postgres|${DATABASE_URL}|" "${OUTPUT_FILE}"
sed_i "s|TAMILOCR_API_CORS_ORIGINS=\\[\"https://app.tamilocr.org\"\\]|TAMILOCR_API_CORS_ORIGINS=[\"${CORS_ORIGIN}\"]|" "${OUTPUT_FILE}"
sed_i "s|generate-a-64-byte-urlsafe-secret-key|${SECRET_KEY}|" "${OUTPUT_FILE}"

chmod 600 "${OUTPUT_FILE}"

echo ""
echo "=== Environment file created: ${OUTPUT_FILE} ==="
echo ""
echo "IMPORTANT: Review the file and customize any additional settings:"
echo "  - TAMILOCR_REDIS_URL (if using external Redis)"
echo "  - TAMILOCR_STORAGE_BACKEND (switch to s3 if using R2)"
echo "  - TAMILOCR_DATABASE_POOL_SIZE (max 15 for Supabase free tier)"
echo "  - TAMILOCR_JWT_EXPIRATION_MINUTES (30 recommended)"
echo "  - TAMILOCR_JWT_REFRESH_EXPIRATION_DAYS (7 recommended)"
echo "  - Resource limits (CPU/memory for Docker)"
echo ""
echo "Then deploy: ./scripts/deploy.sh"
