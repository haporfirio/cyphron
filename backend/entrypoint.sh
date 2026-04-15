#!/bin/sh
set -e

# If arguments provided (fly.toml process command), execute them directly
if [ $# -gt 0 ]; then
    exec "$@"
fi

# Fallback: default behavior for dev/docker-compose (no arguments)
echo "Running database migrations..."
alembic upgrade head

echo "Starting uvicorn..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
