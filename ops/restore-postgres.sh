#!/usr/bin/env bash
set -euo pipefail

: "${DATABASE_URL:?DATABASE_URL must be set}"
: "${BACKUP_FILE:?Set BACKUP_FILE to a verified .dump file}"
if [[ "${RESTORE_CONFIRM:-}" != "YES" ]]; then
  echo "Refusing restore. Set RESTORE_CONFIRM=YES after confirming the target database." >&2
  exit 2
fi
if [[ -f "$BACKUP_FILE.sha256" ]]; then
  (cd "$(dirname "$BACKUP_FILE")" && sha256sum -c "$(basename "$BACKUP_FILE").sha256")
fi
pg_restore --clean --if-exists --no-owner --dbname="$DATABASE_URL" "$BACKUP_FILE"
echo "Restore completed. Verify accounts, progress entries and game sessions before reopening traffic."
