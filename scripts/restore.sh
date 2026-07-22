#!/usr/bin/env bash
# =============================================================================
# TamilOCR Backend - Production Restore Script
# =============================================================================
# Restores TamilOCR from a backup created by backup.sh.
#
# Usage:
#   ./scripts/restore.sh --backup-dir /tmp/tamilocr-backups/20240101_120000 [--env-file .env]
#
# Options:
#   --backup-dir  Path to the backup directory (REQUIRED)
#   --env-file    Path to environment file (default: .env)
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${PROJECT_DIR}"

# --- Configuration ---
ENV_FILE=".env"
BACKUP_DIR=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --backup-dir) BACKUP_DIR="$2"; shift 2 ;;
        --env-file) ENV_FILE="$2"; shift 2 ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

if [[ -z "${BACKUP_DIR}" ]]; then
    echo "ERROR: --backup-dir is required."
    echo "Usage: ./scripts/restore.sh --backup-dir /path/to/backup"
    exit 1
fi

if [[ ! -d "${BACKUP_DIR}" ]]; then
    echo "ERROR: Backup directory '${BACKUP_DIR}' not found."
    exit 1
fi

if [[ ! -f "${ENV_FILE}" ]]; then
    echo "WARNING: Environment file '${ENV_FILE}' not found."
fi

echo "=== TamilOCR Restore ==="
echo "Backup directory: ${BACKUP_DIR}"
echo ""

# --- Show manifest ---
if [[ -f "${BACKUP_DIR}/MANIFEST.txt" ]]; then
    echo "Backup manifest:"
    cat "${BACKUP_DIR}/MANIFEST.txt"
    echo ""
fi

# --- Confirmation ---
echo "WARNING: This will overwrite current data."
read -r -p "Continue with restore? [y/N] " CONFIRM
if [[ "${CONFIRM}" != "y" && "${CONFIRM}" != "Y" ]]; then
    echo "Restore cancelled."
    exit 0
fi

# --- 1. Database Restore ---
restore_database() {
    local backup_file="${BACKUP_DIR}/database.dump"
    if [[ ! -f "${backup_file}" ]]; then
        echo "SKIP: No database backup found at ${backup_file}"
        return
    fi

    echo "--- Database restore ---"
    DB_URL="$(grep "^TAMILOCR_DATABASE_URL=" "${ENV_FILE}" 2>/dev/null | cut -d'=' -f2- || true)"
    if [[ -z "${DB_URL}" ]]; then
        echo "SKIP: Database URL not configured."
        return
    fi

    SYNC_URL="${DB_URL/+asyncpg/}"

    if command -v pg_restore &>/dev/null; then
        echo "Restoring database from ${backup_file}..."
        PGPASSWORD="$(echo "${SYNC_URL}" | sed -n 's|.*://[^:]*:\([^@]*\)@.*|\1|p')" \
        pg_restore \
            --dbname="${SYNC_URL}" \
            --clean \
            --if-exists \
            --no-owner \
            --no-acl \
            --jobs=4 \
            "${backup_file}" 2>&1 || {
            echo "ERROR: Database restore failed."
            return 1
        }
        echo "Database restore complete."
    else
        echo "SKIP: pg_restore not installed."
    fi
}

# --- 2. Redis Restore ---
restore_redis() {
    local backup_file="${BACKUP_DIR}/redis.rdb"
    if [[ ! -f "${backup_file}" ]]; then
        echo "SKIP: No Redis backup found at ${backup_file}"
        return
    fi

    echo "--- Redis restore ---"
    if docker compose --env-file "${ENV_FILE}" ps --services 2>/dev/null | grep -q "^redis$"; then
        echo "Stopping Redis service..."
        docker compose --env-file "${ENV_FILE}" stop redis
        echo "Copying RDB backup..."
        docker compose --env-file "${ENV_FILE}" cp "${backup_file}" redis:/data/dump.rdb
        echo "Starting Redis service..."
        docker compose --env-file "${ENV_FILE}" start redis
        echo "Redis restore complete."
    else
        echo "SKIP: Redis service not running."
    fi
}

# --- 3. Storage Restore ---
restore_storage() {
    local backup_file="${BACKUP_DIR}/storage.tar.gz"
    if [[ ! -f "${backup_file}" ]]; then
        echo "SKIP: No storage backup found at ${backup_file}"
        return
    fi

    echo "--- Storage restore ---"
    if docker compose --env-file "${ENV_FILE}" ps --services 2>/dev/null | grep -q "^api$"; then
        STORAGE_PATH="$(grep "^TAMILOCR_STORAGE_LOCAL_PATH=" "${ENV_FILE}" 2>/dev/null | cut -d'=' -f2- || echo "/app/data/storage")"
        echo "Restoring storage to ${STORAGE_PATH}..."
        docker compose --env-file "${ENV_FILE}" exec -T api mkdir -p "${STORAGE_PATH}"
        docker compose --env-file "${ENV_FILE}" cp "${backup_file}" api:/tmp/storage_restore.tar.gz
        docker compose --env-file "${ENV_FILE}" exec -T api tar xzf "/tmp/storage_restore.tar.gz" -C /
        echo "Storage restore complete."
    else
        echo "SKIP: API service not running."
    fi
}

# --- Execute restores ---
restore_database || true
restore_redis || true
restore_storage || true

# --- Post-restore verification ---
echo "=== Post-restore verification ==="
"${SCRIPT_DIR}/verify.sh" --env-file "${ENV_FILE}" || {
    echo "WARNING: Post-restore verification reported issues."
}

echo "=== Restore complete ==="
echo ""
echo "If a version rollback was also needed:"
echo "  1. Check out the previous version: git checkout <previous-tag>"
echo "  2. Rebuild and redeploy: docker compose build && ./scripts/deploy.sh"
echo "  3. Run database migrations if the backup was from an older schema:"
echo "     alembic upgrade head"
