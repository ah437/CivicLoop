#!/usr/bin/env bash
# Proves the newest backup can be restored, without touching the live database.
# Restores it into a scratch database on the same server, compares row counts, then drops it.
#   ./scripts/restore_check.sh
set -euo pipefail
cd "$(dirname "$0")/.."
set -a
# shellcheck source=/dev/null
. ./.env
set +a
: "${BACKUP_DATABASE_URL:?only for a database outside Compose, such as Azure}"
file=$(find backups -name 'civicloop_*.dump' | sort | tail -1)
scratch="${BACKUP_DATABASE_URL/\/civicloop\?//restore_check?}"
count() { psql "$1" -Atc "SELECT (SELECT count(*) FROM core.request) || ' requests, ' || (SELECT count(*) FROM core.event) || ' events, ' || (SELECT count(*) FROM msg.outbox) || ' messages'"; }
started=$SECONDS
psql -q "$BACKUP_DATABASE_URL" -c 'DROP DATABASE IF EXISTS restore_check WITH (FORCE)' -c 'CREATE DATABASE restore_check'
pg_restore --no-owner --exit-on-error --dbname="$scratch" "$file"
live=$(count "$BACKUP_DATABASE_URL") restored=$(count "$scratch")
psql -q "$BACKUP_DATABASE_URL" -c 'DROP DATABASE restore_check'
echo "backup:   $file"
echo "live:     $live (now)"
echo "restored: $restored, in $((SECONDS - started)) s"
