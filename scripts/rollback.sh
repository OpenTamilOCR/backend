#!/usr/bin/env bash
# =============================================================================
# TamilOCR Backend - Production Rollback Script
# =============================================================================
# This script rolls back the application to a previous Docker image version.
# It assumes Docker images are tagged with version tags (e.g., tamilocr-api:0.1.0).
#
# Usage:
#   ./scripts/rollback.sh [--version <tag>] [--env-file .env]
#
# Options:
#   --version    Docker image tag to roll back to (e.g., 0.1.0)
#   --env-file   Path to environment file (default: .env)
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${PROJECT_DIR}"

# --- Configuration ---
ENV_FILE=".env"
ROLLBACK_VERSION=""

# Parse arguments
while [[ $# -gt 0 ]]; do
    case "$1" in
        --version) ROLLBACK_VERSION="$2"; shift 2 ;;
        --env-file) ENV_FILE="$2"; shift 2 ;;
        *) echo "Unknown option: $1"; exit 1 ;;
    esac
done

if [[ ! -f "${ENV_FILE}" ]]; then
    echo "ERROR: Environment file '${ENV_FILE}' not found."
    exit 1
fi

# --- Check if docker compose is running ---
if ! docker compose --env-file "${ENV_FILE}" ps --services 2>/dev/null | grep -q .; then
    echo "INFO: No running services found. Nothing to roll back."
    exit 0
fi

echo "=== Current deployment status ==="
docker compose --env-file "${ENV_FILE}" ps

# --- Save current image tags for rollback history ---
echo "=== Saving current image information ==="
CURRENT_IMAGES="/tmp/tamilocr-rollback-current-images.txt"
docker compose --env-file "${ENV_FILE}" images > "${CURRENT_IMAGES}" 2>&1 || true
cat "${CURRENT_IMAGES}"

# --- Rollback by version tag ---
if [[ -n "${ROLLBACK_VERSION}" ]]; then
    echo "=== Rolling back to version: ${ROLLBACK_VERSION} ==="

    SERVICES=("api" "worker" "beat")
    for svc in "${SERVICES[@]}"; do
        image_name="tamilocr-${svc}:${ROLLBACK_VERSION}"
        echo "Setting ${svc} to image: ${image_name}"
        export TAG="${ROLLBACK_VERSION}"

        # Check if image exists locally
        if docker image inspect "${image_name}" >/dev/null 2>&1; then
            echo "Image ${image_name} found locally."
        else
            echo "WARNING: Image ${image_name} not found locally. Will attempt to pull."
            echo "         If using a registry, ensure the image is available."
        fi
    done

    # Update docker-compose to use specific version tag by
    # modifying the image references via environment variable
    # The compose file uses tamilocr-api:latest, etc.
    # We override by setting COMPOSE_FILE and using versioned images
fi

# --- Redeploy previous version ---
echo "=== Redeploying services ==="

# For a simple rollback, we just restart with the previous images
# (Docker Compose caches images by tag; to truly roll back, you'd
# re-tag the old image or use a registry with versioned tags)
docker compose --env-file "${ENV_FILE}" up -d --force-recreate --remove-orphans

# --- Verify rollback ---
echo "=== Verifying rollback ==="

"${SCRIPT_DIR}/verify.sh" --env-file "${ENV_FILE}" || {
    echo "ERROR: Rollback verification failed."
    echo "Manual intervention required."
    exit 1
}

echo "=== Rollback complete ==="
docker compose --env-file "${ENV_FILE}" ps

echo ""
echo "Rollback Notes:"
echo "  1. This script redeploys the currently built images."
echo "  2. For a true version rollback, use:"
echo "     docker compose -f docker-compose.yml build --no-cache"
echo "     after checking out the previous version:"
echo "     git checkout <previous-tag>"
echo "  3. If database migrations were applied in the failed deployment,"
echo "     a database restore may be required FIRST."
echo "     See: docs/deploy/deployment-guide.md#rollback"
echo "  4. If the rollback itself fails, restore from backup:"
echo "     See: docs/operations/disaster-recovery.md"
