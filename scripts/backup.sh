#!/usr/bin/env bash
# =============================================================================
# TamilOCR Backend - Production Backup Script
# =============================================================================
# Creates backups of all persistent data for the TamilOCR platform.
#
# Usage:
#   ./scripts/backup.sh [--output-dir /tmp/backups] [--env-file .env]
#
# Options:
#   --output-dir  Backup destination directory (default: /tmp/tamilocr-backups)
#   --env-file    Path to environment file (default: .env)
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"

cd "${PROJECT_DIR}"

# --- Configuration ---
ENV_FILE=".env"
BACKUP_DIR="/tmp/tamilocr-backups"
RETENTION_DAYS=30

while [[ $# -gt 0 ]]; do
    case "$1" in
        --output-dir) BACKUP_DIR="$2"; shift 2 ;;
        --env-file) ENV_FILE="$2"; shift 2 ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

mkdir -p "${BACKUP_DIR}/${TIMESTAMP}"

if [[ ! -f "${ENV_FILE}" ]]; then
    echo "WARNING: Environment file '${ENV_FILE}' not found. Some backups may fail."
fi

echo "=== TamilOCR Backup - ${TIMESTAMP} ==="
echo "Backup directory: ${BACKUP_DIR}/${TIMESTAMP}"

# --- 1. Database Backup (PostgreSQL via supabase/pg_dump) ---
backup_database() {
    echo "--- Database backup ---"
    DB_URL="$(grep "^TAMILOCR_DATABASE_URL=" "${ENV_FILE}" 2>/dev/null | cut -d'=' -f2- || true)"
    if [[ -z "${DB_URL}" || "${DB_URL}" == *"user:password"* ]]; then
        echo "SKIP: Database URL not configured or still using placeholder."
        return
    fi

    # Extract connection details from asyncpg URL (postgresql+asyncpg:// -> postgresql://)
    SYNC_URL="${DB_URL/+asyncpg/}"
    BACKUP_FILE="${BACKUP_DIR}/${TIMESTAMP}/database.dump"

    echo "Backing up database to ${BACKUP_FILE}..."

    if command -v pg_dump &>/dev/null; then
        PGPASSWORD="$(echo "${SYNC_URL}" | sed -n 's|.*://[^:]*:\([^@]*\)@.*|\1|p')" \
        pg_dump \
            --dbname="${SYNC_URL}" \
            --format=custom \
            --compress=9 \
            --no-owner \
            --no-acl \
            --file="${BACKUP_FILE}" \
            2>&1 || {
            echo "WARNING: Database backup failed. Is pg_dump installed and the database reachable?"
            return 1
        }
        echo "Database backup complete: $(du -h "${BACKUP_FILE}" | cut -f1)"
    else
        echo "SKIP: pg_dump not installed. Install postgresql-client for database backups."
    fi
}

# --- 2. Redis Backup (via docker compose exec) ---
backup_redis() {
    echo "--- Redis backup ---"
    REDIS_BACKUP="${BACKUP_DIR}/${TIMESTAMP}/redis.rdb"

    if docker compose --env-file "${ENV_FILE}" ps --services 2>/dev/null | grep -q "^redis$"; then
        echo "Instructing Redis to save RDB snapshot..."
        docker compose --env-file "${ENV_FILE}" exec -T redis redis-cli SAVE 2>&1 || {
            echo "WARNING: Redis SAVE command failed."
            return 1
        }

        echo "Copying Redis RDB file..."
        docker compose --env-file "${ENV_FILE}" cp redis:/data/dump.rdb "${REDIS_BACKUP}" 2>&1 || {
            echo "WARNING: Could not copy Redis RDB file."
            return 1
        }
        echo "Redis backup complete: $(du -h "${REDIS_BACKUP}" | cut -f1)"
    else
        echo "SKIP: Redis service not running or not found in Docker Compose."
    fi
}

# --- 3. Application Data Backup (local storage) ---
backup_storage() {
    echo "--- Storage backup ---"
    STORAGE_PATH="$(grep "^TAMILOCR_STORAGE_LOCAL_PATH=" "${ENV_FILE}" 2>/dev/null | cut -d'=' -f2- || echo "/app/data/storage")"

    if docker compose --env-file "${ENV_FILE}" ps --services 2>/dev/null | grep -q "^api$"; then
        STORAGE_BACKUP="${BACKUP_DIR}/${TIMESTAMP}/storage.tar.gz"
        echo "Backing up application storage..."
        docker compose --env-file "${ENV_FILE}" exec -T api tar czf - "${STORAGE_PATH}" > "${STORAGE_BACKUP}" 2>&1 || {
            echo "WARNING: Storage backup failed."
            return 1
        }
        echo "Storage backup complete: $(du -h "${STORAGE_BACKUP}" | cut -f1)"
    else
        echo "SKIP: API service not running."
    fi
}

# --- 4. Configuration Backup ---
backup_config() {
    echo "--- Configuration backup ---"
    CONFIG_BACKUP="${BACKUP_DIR}/${TIMESTAMP}/config.tar.gz"

    tar czf "${CONFIG_BACKUP}" \
        --exclude=".env" \
        --exclude="__pycache__" \
        --exclude="*.pyc" \
        --exclude=".git" \
        deploy/ \
        docker-compose.yml \
        docker-entrypoint.sh \
        Dockerfile \
        Makefile \
        pyproject.toml \
        alembic.ini \
        migrations/versions/ \
        2>&1 || {
        echo "WARNING: Configuration backup failed."
        return 1
    }
    echo "Configuration backup complete: $(du -h "${CONFIG_BACKUP}" | cut -f1)"
}

# --- Execute backups ---
backup_database || true
backup_redis || true
backup_storage || true
backup_config || true

# --- Create manifest ---
echo "=== Creating backup manifest ==="
MANIFEST="${BACKUP_DIR}/${TIMESTAMP}/MANIFEST.txt"
{
    echo "TamilOCR Backup Manifest"
    echo "========================"
    echo "Timestamp: ${TIMESTAMP}"
    echo "Hostname:  $(hostname)"
    echo "Version:   $(cat VERSION 2>/dev/null || echo 'unknown')"
    echo ""
    echo "Files:"
    ls -lh "${BACKUP_DIR}/${TIMESTAMP}/" 2>/dev/null || echo "No files"
} > "${MANIFEST}"
echo "Manifest created."

# --- Cleanup old backups ---
echo "=== Cleaning up backups older than ${RETENTION_DAYS} days ==="
find "${BACKUP_DIR}" -maxdepth 1 -type d -mtime "+${RETENTION_DAYS}" -exec rm -rf {} + 2>/dev/null || true

# --- Summary ---
echo ""
echo "=== Backup complete ==="
echo "Location: ${BACKUP_DIR}/${TIMESTAMP}/"
ls -lh "${BACKUP_DIR}/${TIMESTAMP}/"

echo ""
echo "Next steps:"
echo "  1. Verify backup integrity: ./scripts/verify.sh --backup ${BACKUP_DIR}/${TIMESTAMP}"
echo "  2. For off-site backup, copy to S3/R2:"
echo "     aws s3 cp --recursive ${BACKUP_DIR}/${TIMESTAMP}/ s3://tamilocr-backups/"
echo "  3. To restore from this backup:"
echo "     ./scripts/restore.sh --backup-dir ${BACKUP_DIR}/${TIMESTAMP}"
