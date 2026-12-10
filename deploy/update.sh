#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/opt/skincare-graph}"
ENV_FILE="${ENV_FILE:-$REPO_DIR/.env.server}"
COMPOSE_FILE="$REPO_DIR/deploy/docker-compose.server.yml"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "File konfigurasi tidak ditemukan: $ENV_FILE" >&2
  exit 1
fi

cd "$REPO_DIR"

echo "[$(date -Is)] mengambil update dari origin/main"
git fetch --prune origin main
git pull --ff-only origin main

echo "[$(date -Is)] menerapkan docker compose"
docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE" up -d

echo "[$(date -Is)] selesai"
