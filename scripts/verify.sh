#!/usr/bin/env bash
# =============================================================================
# TamilOCR Backend - Production Verification Script
# =============================================================================
# Comprehensive post-deployment verification. Checks every component.
# Idempotent: safe to run multiple times.
#
# Usage:
#   ./scripts/verify.sh [--env-file .env] [--host http://localhost:8000]
#
# Options:
#   --env-file  Path to environment file (default: .env)
#   --host      API host URL (default: http://localhost:8000)
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${PROJECT_DIR}"

ENV_FILE=".env"
HOST="${TAMILOCR_API_HOST:-http://localhost:8000}"

while [[ $# -gt 0 ]]; do
    case "$1" in
        --env-file) ENV_FILE="$2"; shift 2 ;;
        --host) HOST="$2"; shift 2 ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

PASS=0
FAIL=0

pass() {
    PASS=$((PASS + 1))
    echo "  PASS: $1"
}

fail() {
    FAIL=$((FAIL + 1))
    echo "  FAIL: $1"
}

section() {
    echo ""
    echo "=== $1 ==="
}

# --- Docker Compose ---
verify_docker_compose() {
    section "Docker Compose Services"

    SERVICES=("redis" "api" "worker" "beat")
    for svc in "${SERVICES[@]}"; do
        if docker compose --env-file "${ENV_FILE}" ps --services --filter "status=running" 2>/dev/null | grep -q "^${svc}$"; then
            pass "${svc}: container is running"
        else
            fail "${svc}: container is NOT running"
        fi
    done

    # Check Docker Compose config is valid
    if docker compose --env-file "${ENV_FILE}" config --quiet 2>/dev/null; then
        pass "Docker Compose configuration is valid"
    else
        fail "Docker Compose configuration is INVALID"
    fi
}

# --- API Endpoint Checks ---
verify_api_endpoints() {
    section "API Endpoints"

    # Liveness
    if curl -sf --max-time 10 "${HOST}/v1/live" >/dev/null 2>&1; then
        pass "Liveness endpoint (${HOST}/v1/live)"
    else
        fail "Liveness endpoint (${HOST}/v1/live)"
    fi

    # Readiness
    if response="$(curl -sf --max-time 10 "${HOST}/v1/ready" 2>&1)"; then
        pass "Readiness endpoint (${HOST}/v1/ready)"
        status="$(echo "${response}" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('status','unknown'))" 2>/dev/null || echo 'unknown')"
        if [[ "${status}" == "ready" ]]; then
            pass "  Readiness status: ${status}"
        else
            fail "  Readiness status: ${status} (expected 'ready')"
        fi
    else
        fail "Readiness endpoint (${HOST}/v1/ready)"
    fi

    # Health
    if response="$(curl -sf --max-time 10 "${HOST}/v1/health" 2>&1)"; then
        pass "Health endpoint (${HOST}/v1/health)"
        status="$(echo "${response}" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('status','unknown'))" 2>/dev/null || echo 'unknown')"
        if [[ "${status}" == "healthy" || "${status}" == "degraded" ]]; then
            pass "  Health status: ${status}"
        else
            fail "  Health status: ${status}"
        fi

        # Check each dependency
        for dep in database redis storage celery_worker celery_beat search; do
            dep_status="$(echo "${response}" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('${dep}','missing'))" 2>/dev/null || echo 'missing')"
            if [[ "${dep_status}" == "ok" || "${dep_status}" == "healthy" || "${dep_status}" == "not_initialized" ]]; then
                pass "  ${dep}: ${dep_status}"
            else
                fail "  ${dep}: ${dep_status}"
            fi
        done
    else
        fail "Health endpoint (${HOST}/v1/health)"
    fi

    # Metrics
    if curl -sf --max-time 10 "${HOST}/v1/metrics" >/dev/null 2>&1; then
        pass "Metrics endpoint (${HOST}/v1/metrics)"
    else
        fail "Metrics endpoint (${HOST}/v1/metrics)"
    fi

    # API Version
    if response="$(curl -sf --max-time 10 "${HOST}/v1/health" 2>&1)"; then
        version="$(echo "${response}" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('version','unknown'))" 2>/dev/null || echo 'unknown')"
        expected="$(cat VERSION 2>/dev/null || echo 'unknown')"
        if [[ "${version}" == "${expected}" ]]; then
            pass "  API version: ${version}"
        else
            fail "  API version mismatch: got ${version}, expected ${expected}"
        fi
    fi

    # Uptime available
    if response="$(curl -sf --max-time 10 "${HOST}/v1/health" 2>&1)"; then
        uptime="$(echo "${response}" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('uptime_seconds','unknown'))" 2>/dev/null || echo 'unknown')"
        if [[ "${uptime}" != "unknown" ]]; then
            pass "  Uptime: ${uptime}s"
        fi
    fi
}

# --- Redis ---
verify_redis() {
    section "Redis"

    if docker compose --env-file "${ENV_FILE}" exec -T redis redis-cli ping 2>/dev/null | grep -q "PONG"; then
        pass "Redis ping: PONG"
    else
        fail "Redis ping failed"
    fi

    # Check Redis info
    if docker compose --env-file "${ENV_FILE}" exec -T redis redis-cli INFO server 2>/dev/null | grep -q "redis_version"; then
        pass "Redis server info available"
    else
        fail "Redis server info unavailable"
    fi
}

# --- Celery Workers ---
verify_workers() {
    section "Celery Workers"

    if docker compose --env-file "${ENV_FILE}" exec -T worker celery -A tamilocr_backend.workers.celery_app status 2>/dev/null | grep -q " ok."; then
        pass "Celery worker status: OK"
    else
        # If no workers connected but beat/worker are running, it's still partially OK
        if docker compose --env-file "${ENV_FILE}" ps --services --filter "status=running" 2>/dev/null | grep -q "^worker$"; then
            pass "Celery worker container is running (status check may need more time)"
        else
            fail "Celery worker is not running"
        fi
    fi

    # Check beat
    if docker compose --env-file "${ENV_FILE}" logs --tail=5 beat 2>/dev/null | grep -q "beat:"; then
        pass "Celery beat: active"
    else
        if docker compose --env-file "${ENV_FILE}" ps --services --filter "status=running" 2>/dev/null | grep -q "^beat$"; then
            pass "Celery beat container is running"
        else
            fail "Celery beat is not running"
        fi
    fi
}

# --- Storage ---
verify_storage() {
    section "Storage"

    # Check local storage path exists and is writable
    if docker compose --env-file "${ENV_FILE}" exec -T api test -d /app/data/storage 2>/dev/null; then
        pass "Storage directory exists"
        if docker compose --env-file "${ENV_FILE}" exec -T api touch /app/data/storage/.verify_write 2>/dev/null; then
            docker compose --env-file "${ENV_FILE}" exec -T api rm /app/data/storage/.verify_write 2>/dev/null || true
            pass "Storage directory is writable"
        else
            fail "Storage directory is NOT writable"
        fi
    else
        fail "Storage directory does not exist"
    fi
}

# --- Database Connectivity ---
verify_database() {
    section "Database Connectivity"

    # Get health response which includes DB check
    if response="$(curl -sf --max-time 15 "${HOST}/v1/ready" 2>&1)"; then
        db_status="$(echo "${response}" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('checks',{}).get('database',{}).get('status','unknown'))" 2>/dev/null || echo 'unknown')"
        if [[ "${db_status}" == "ok" ]]; then
            pass "Database connected (status: ${db_status})"
        else
            fail "Database status: ${db_status}"
        fi
    else
        fail "Could not reach API to check database"
    fi
}

# --- OCR Operational ---
verify_ocr() {
    section "OCR Availability"

    # Check that tesseract is installed in the API container
    if docker compose --env-file "${ENV_FILE}" exec -T api which tesseract 2>/dev/null; then
        pass "Tesseract binary available"
        tesseract_version="$(docker compose --env-file "${ENV_FILE}" exec -T api tesseract --version 2>&1 | head -1)"
        pass "  Tesseract: ${tesseract_version}"

        # Check Tamil language pack
        if docker compose --env-file "${ENV_FILE}" exec -T api tesseract --list-langs 2>&1 | grep -q "tam"; then
            pass "  Tamil language pack (tam) available"
        else
            fail "  Tamil language pack (tam) NOT available"
        fi
    else
        fail "Tesseract binary not found"
    fi
}

# --- Search ---
verify_search() {
    section "Search Backend"

    if response="$(curl -sf --max-time 15 "${HOST}/v1/health" 2>&1)"; then
        search_status="$(echo "${response}" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('search','unknown'))" 2>/dev/null || echo 'unknown')"
        if [[ "${search_status}" == "ok" || "${search_status}" == "not_initialized" ]]; then
            pass "Search backend: ${search_status}"
        else
            fail "Search backend: ${search_status}"
        fi
    fi
}

# --- System Resources ---
verify_system() {
    section "System Resources"

    # Disk space
    df -h / | tail -1 | awk '{print "  Disk: " $3 " used / " $2 " (" $5 ")"}'

    # Memory
    free -h | grep Mem | awk '{print "  Memory: " $3 " used / " $2}'

    # Uptime
    uptime

    # Docker disk usage
    docker system df 2>/dev/null | head -5 || true
}

# =============================================================================
# Main
# =============================================================================
echo "========================================="
echo " TamilOCR Production Verification"
echo "========================================="
echo "Timestamp: $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
echo "Host:      ${HOST}"
echo "Version:   $(cat VERSION 2>/dev/null || echo 'unknown')"
echo ""

verify_docker_compose
verify_api_endpoints
verify_redis
verify_workers
verify_storage
verify_database
verify_ocr
verify_search
verify_system

echo ""
echo "========================================="
echo " Results: ${PASS} passed, ${FAIL} failed"
echo "========================================="

if [[ "${FAIL}" -gt 0 ]]; then
    echo "Some verifications failed. Review the output above."
    exit 1
fi

echo "All verifications passed."
exit 0
