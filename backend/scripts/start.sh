#!/usr/bin/env bash
# Production entrypoint: apply migrations, then serve.
set -euo pipefail

echo "Running database migrations..."
alembic upgrade head

if [ "${HIRELOOP_DEMO_MODE:-false}" = "true" ]; then
  echo "Ensuring demo tenant exists..."
  if ! python scripts/seed_demo.py; then
    echo "WARNING: demo seed failed — API will start without fresh demo data." >&2
  fi
fi

echo "Starting HireLoop API..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
