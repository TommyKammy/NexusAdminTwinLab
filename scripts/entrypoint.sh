#!/usr/bin/env sh
set -eu
alembic upgrade head
if [ "$#" -gt 0 ]; then
  exec "$@"
fi
exec uvicorn nexus_admin_twin_lab.app:create_app --factory --host 0.0.0.0 --port "${PORT:-8080}"
