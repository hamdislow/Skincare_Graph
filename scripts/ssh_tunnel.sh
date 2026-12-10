#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
ENV_FILE="${ENV_FILE:-$REPO_DIR/.env.remote}"

if [[ -f "$ENV_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi

TARGET="${1:-${REMOTE_HOST:-}}"
BOLT_PORT="${2:-${TUNNEL_BOLT_PORT:-17687}}"
HTTP_PORT="${3:-${TUNNEL_HTTP_PORT:-17474}}"

if [[ -z "$TARGET" ]]; then
  echo "Target SSH belum diisi." >&2
  echo "Isi REMOTE_HOST di .env.remote atau jalankan:" >&2
  echo "  $0 user@ip-server" >&2
  exit 1
fi

echo "Membuka tunnel ke $TARGET"
echo "  Neo4j Browser : http://localhost:$HTTP_PORT"
echo "  Neo4j Bolt    : localhost:$BOLT_PORT"
echo "Tekan Ctrl+C untuk menutup tunnel."

exec ssh -N \
  -o ExitOnForwardFailure=yes \
  -L "${HTTP_PORT}:127.0.0.1:7474" \
  -L "${BOLT_PORT}:127.0.0.1:7687" \
  "$TARGET"
