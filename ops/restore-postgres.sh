#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
: "${BACKUP_FILE:?Set BACKUP_FILE to a verified .dump file}"
if [[ "${RESTORE_CONFIRM:-}" != "YES" ]]; then
  echo "Refusing restore. Set RESTORE_CONFIRM=YES after confirming the target database." >&2
  exit 2
fi
if [[ -f "$BACKUP_FILE.sha256" ]]; then
  (cd "$(dirname "$BACKUP_FILE")" && sha256sum -c "$(basename "$BACKUP_FILE").sha256")
fi

if [[ -n "${DATABASE_URL:-}" ]]; then
  pg_restore --clean --if-exists --no-owner --dbname="$DATABASE_URL" "$BACKUP_FILE"
else
  # The dump is streamed into the private PostgreSQL container.
  cat "$BACKUP_FILE" | docker compose -f "$ROOT_DIR/docker-compose.production.yml" exec -T db sh -c \
    'pg_restore --username="$POSTGRES_USER" --clean --if-exists --no-owner --dbname="$POSTGRES_DB" -'
fi
echo "Restore completed. Verify accounts, progress entries and game sessions before reopening traffic."
