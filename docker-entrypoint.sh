#!/bin/bash
set -e

MIGRATE_LOCK="/tmp/alembic_migrate.lock"

# Run migrations with a file-based lock to prevent concurrent runs
# across multiple replicas (uses flock for atomicity within the container).
(
    flock -x -w 60 200 || {
        echo "ERROR: Could not acquire migration lock within 60 seconds"
        exit 1
    }

    echo "Running database migrations..."
    alembic upgrade head
    echo "Migrations completed successfully."

) 200>"${MIGRATE_LOCK}"

echo "Starting application..."
exec "$@"
