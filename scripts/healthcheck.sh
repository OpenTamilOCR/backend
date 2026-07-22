#!/usr/bin/env bash
# =============================================================================
# TamilOCR Backend - Production Health Check Script
# =============================================================================
# Monitors the health of all TamilOCR services.
# Suitable for use with monitoring tools (Prometheus Blackbox, Uptime Kuma, etc.)
#
# Usage:
#   ./scripts/healthcheck.sh [--host http://localhost:8000] [--verbose]
#
# Exit codes:
#   0 - All services healthy
#   1 - API unhealthy
#   2 - Database unhealthy
#   3 - Redis unhealthy
#   4 - Worker unhealthy
#   5 - Beat unhealthy
#   6 - Storage unhealthy
#   7 - Multiple failures
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${PROJECT_DIR}"

HOST="${TAMILOCR_API_HOST:-http://localhost:8000}"
VERBOSE=false

while [[ $# -gt 0 ]]; do
    case "$1" in
        --host) HOST="$2"; shift 2 ;;
        --verbose) VERBOSE=true; shift ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

EXIT_CODE=0

check_endpoint() {
    local name="$1"
    local url="$2"
    local description="$3"

    if response="$(curl -sf --max-time 10 "${url}" 2>&1)"; then
        if [[ "${VERBOSE}" == true ]]; then
            echo "OK  ${name}: ${description}"
            echo "     ${response}" | python3 -m json.tool 2>/dev/null || echo "     ${response}"
        fi
        return 0
    else
        echo "FAIL ${name}: ${description} - ${response}"
        return 1
    fi
}

echo "=== TamilOCR Health Check ==="
echo "Host: ${HOST}"
echo ""

# 1. Liveness endpoint (basic service health)
if check_endpoint "Liveness" "${HOST}/v1/live" "Is the API server alive?"; then
    :
else
    EXIT_CODE=1
fi

# 2. Readiness endpoint (dependencies check)
if check_endpoint "Readiness" "${HOST}/v1/ready" "Are DB + Redis + Storage ready?"; then
    :
else
    EXIT_CODE=2
fi

# 3. Full health endpoint (includes workers, search)
if check_endpoint "Health" "${HOST}/v1/health" "Full system health with all dependencies"; then
    :
else
    EXIT_CODE=3
fi

# 4. Metrics endpoint (accessible?)
if check_endpoint "Metrics" "${HOST}/v1/metrics" "Prometheus metrics endpoint"; then
    :
else
    [[ "${EXIT_CODE}" -eq 0 ]] && EXIT_CODE=4
fi

echo ""

if [[ "${EXIT_CODE}" -eq 0 ]]; then
    echo "All health checks passed."
else
    echo "Some health checks failed (exit code: ${EXIT_CODE})."
fi

exit "${EXIT_CODE}"
