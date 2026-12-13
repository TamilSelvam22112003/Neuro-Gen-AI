#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/neuro-gen-ai}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$BACKUP_DIR"
FILE="$BACKUP_DIR/neuro-gen-ai-$STAMP.dump"

if [[ -n "${DATABASE_URL:-}" ]]; then
  pg_dump "$DATABASE_URL" --format=custom --compress=9 --no-owner --file="$FILE"
else
  # Uses the private PostgreSQL container; the database port need not be public.
  docker compose -f "$ROOT_DIR/docker-compose.production.yml" exec -T db sh -c \
    'pg_dump --username="$POSTGRES_USER" --dbname="$POSTGRES_DB" --format=custom --compress=9 --no-owner' > "$FILE"
fi

sha256sum "$FILE" > "$FILE.sha256"
chmod 600 "$FILE" "$FILE.sha256"
find "$BACKUP_DIR" -type f -name 'neuro-gen-ai-*.dump*' -mtime +"$RETENTION_DAYS" -delete

# Optional off-site copy. Configure AWS CLI credentials on the server, not in Git.
if [[ -n "${BACKUP_S3_BUCKET:-}" ]]; then
  command -v aws >/dev/null || { echo "aws CLI is required when BACKUP_S3_BUCKET is set" >&2; exit 1; }
  aws s3 cp "$FILE" "s3://$BACKUP_S3_BUCKET/neuro-gen-ai/$(basename "$FILE")" --sse AES256
  aws s3 cp "$FILE.sha256" "s3://$BACKUP_S3_BUCKET/neuro-gen-ai/$(basename "$FILE.sha256")" --sse AES256
fi

echo "Backup created: $FILE"
