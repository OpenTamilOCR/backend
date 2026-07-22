#!/usr/bin/env bash
# =============================================================================
# TamilOCR Backend - Production Deploy Script
# =============================================================================
# Idempotent deployment script for DigitalOcean + Docker Compose + Supabase.
#
# Usage:
#   ./scripts/deploy.sh [--no-cache] [--env-file .env.production]
#
# Options:
#   --no-cache     Build Docker images without cache
#   --env-file     Path to environment file (default: .env)
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${PROJECT_DIR}"

# --- Configuration ---
ENV_FILE=".env"
BUILD_CACHE=""

# Parse arguments
while [[ $# -gt 0 ]]; do
    case "$1" in
        --no-cache) BUILD_CACHE="--no-cache"; shift ;;
        --env-file) ENV_FILE="$2"; shift 2 ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

if [[ ! -f "${ENV_FILE}" ]]; then
    echo "ERROR: Environment file '${ENV_FILE}' not found."
    echo "Copy deploy/env/.env.production.example to ${ENV_FILE} and fill in values."
    exit 1
fi

# --- Pre-deployment validation ---
echo "=== Pre-deployment validation ==="

# Validate required variables
REQUIRED_VARS=(
    "TAMILOCR_DATABASE_URL"
    "TAMILOCR_REDIS_URL"
    "TAMILOCR_SECRET_KEY"
    "TAMILOCR_API_CORS_ORIGINS"
)

for var in "${REQUIRED_VARS[@]}"; do
    val="$(grep "^${var}=" "${ENV_FILE}" | cut -d'=' -f2-)"
    if [[ -z "${val}" || "${val}" == *"change-this"* || "${val}" == *"generate-a-"* || "${val}" == *"your-"* ]]; then
        echo "ERROR: ${var} is missing, unset, or still contains placeholder value."
        echo "       Set a real value in ${ENV_FILE} before deploying."
        exit 1
    fi
done

# Validate CORS origins do not contain wildcard
CORS_VAL="$(grep "^TAMILOCR_API_CORS_ORIGINS=" "${ENV_FILE}" | cut -d'=' -f2-)"
if [[ "${CORS_VAL}" == *"*"* ]]; then
    echo "ERROR: TAMILOCR_API_CORS_ORIGINS must not contain wildcard '*' in production."
    exit 1
fi

# Validate debug is false
DEBUG_VAL="$(grep "^TAMILOCR_DEBUG=" "${ENV_FILE}" | cut -d'=' -f2-)"
if [[ "${DEBUG_VAL}" == "true" ]]; then
    echo "ERROR: TAMILOCR_DEBUG must be 'false' in production."
    exit 1
fi

echo "Pre-deployment validation passed."

# --- Pull latest images ---
echo "=== Pulling latest images ==="
docker compose --env-file "${ENV_FILE}" pull redis

# --- Build images ---
echo "=== Building Docker images ==="
# shellcheck disable=SC2086
docker compose --env-file "${ENV_FILE}" build ${BUILD_CACHE}

# --- Validate Docker Compose configuration ---
echo "=== Validating Docker Compose configuration ==="
docker compose --env-file "${ENV_FILE}" config --quiet || {
    echo "ERROR: Invalid Docker Compose configuration."
    exit 1
}

# --- Backup current state ---
echo "=== Backing up current state ==="
if docker compose --env-file "${ENV_FILE}" ps --services --filter "status=running" 2>/dev/null | grep -q .; then
    echo "Creating backup of current Docker state..."
    docker compose --env-file "${ENV_FILE}" ps > /tmp/tamilocr-pre-deploy-ps.txt 2>&1 || true
fi

# --- Deploy new version ---
echo "=== Deploying new version ==="
docker compose --env-file "${ENV_FILE}" up -d --remove-orphans

# --- Wait for services to be healthy ---
echo "=== Waiting for services to become healthy ==="
MAX_RETRIES=30
RETRY_INTERVAL=5

wait_for_service() {
    local service="$1"
    local max="$2"
    local interval="$3"
    local count=0

    while [[ $count -lt $max ]]; do
        status="$(docker compose --env-file "${ENV_FILE}" ps --services --filter "status=running" 2>/dev/null | grep "^${service}$" || true)"
        if [[ -n "${status}" ]]; then
            # Check health if available
            health="$(docker inspect --format='{{.State.Health.Status}}' "$(docker compose --env-file "${ENV_FILE}" ps -q "${service}" 2>/dev/null)" 2>/dev/null || echo "none")"
            if [[ "${health}" == "healthy" || "${health}" == "none" ]]; then
                echo "${service}: ready (health: ${health})"
                return 0
            fi
        fi
        count=$((count + 1))
        sleep "${interval}"
    done

    echo "WARNING: ${service} did not become healthy within $((max * interval)) seconds"
    return 1
}

wait_for_service "redis" 10 3 || true
wait_for_service "api" "${MAX_RETRIES}" "${RETRY_INTERVAL}" || true
wait_for_service "worker" "${MAX_RETRIES}" "${RETRY_INTERVAL}" || true
wait_for_service "beat" "${MAX_RETRIES}" "${RETRY_INTERVAL}" || true

# --- Post-deployment verification ---
echo "=== Post-deployment verification ==="

"${SCRIPT_DIR}/verify.sh" --env-file "${ENV_FILE}" || {
    echo "ERROR: Post-deployment verification failed."
    echo "Run './scripts/rollback.sh' to revert."
    exit 1
}

# --- Cleanup old images ---
echo "=== Cleaning up old images ==="
docker image prune -f --filter "until=24h"

echo ""
echo "=== Deployment complete ==="
echo "API:     http://localhost:8000 (internal)"
echo "Health:  http://localhost:8000/v1/health"
echo "Metrics: http://localhost:8000/v1/metrics (internal only)"
echo ""
echo "If using Caddy reverse proxy and Cloudflare DNS,"
echo "the API is accessible at https://api.tamilocr.org"
