#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
ENV_FILE="${ENV_FILE:-$REPO_DIR/.env.server}"
COMPOSE_FILE="$REPO_DIR/deploy/docker-compose.server.yml"
BACKUP_DIR="${BACKUP_DIR:-$REPO_DIR/backups}"
STAMP="$(date +%Y%m%d-%H%M%S)"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "File konfigurasi tidak ditemukan: $ENV_FILE" >&2
  exit 1
fi

mkdir -p "$BACKUP_DIR"
rm -f "$BACKUP_DIR/neo4j.dump"

compose=(docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE")
restart_needed=0

cleanup() {
  if [[ "$restart_needed" -eq 1 ]]; then
    "${compose[@]}" start neo4j >/dev/null 2>&1 || true
  fi
}
trap cleanup EXIT

echo "Menghentikan Neo4j sebentar untuk dump yang konsisten..."
"${compose[@]}" stop neo4j
restart_needed=1

"${compose[@]}" run --rm --no-deps --entrypoint neo4j-admin neo4j \
  database dump neo4j --to-path=/backups

mv "$BACKUP_DIR/neo4j.dump" "$BACKUP_DIR/neo4j-$STAMP.dump"

"${compose[@]}" start neo4j
restart_needed=0

find "$BACKUP_DIR" -maxdepth 1 -name 'neo4j-*.dump' -mtime +7 -delete

echo "Backup selesai: $BACKUP_DIR/neo4j-$STAMP.dump"
