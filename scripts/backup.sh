#!/usr/bin/env bash
# Saves the database to backups/, checks that the file can be read, and keeps 14.
#   ./scripts/backup.sh
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
# shellcheck disable=SC1091
[[ -f .env ]] && { set -a; . ./.env; set +a; }
mkdir -p backups
file="backups/civicloop_$(date -u +%Y-%m-%dT%H%M%SZ).dump"

if [[ -n "${BACKUP_DATABASE_URL:-}" ]]; then          # a database somewhere else, such as Azure
    pg_dump --format=custom --no-owner --dbname="$BACKUP_DATABASE_URL" > "$file.part"
    pg_restore --list "$file.part" > /dev/null
else                                                   # the Compose database
    docker compose exec -T db pg_dump -U postgres --format=custom --no-owner civicloop > "$file.part"
    docker compose exec -T db pg_restore --list < "$file.part" > /dev/null
fi
mv "$file.part" "$file"
find backups -name 'civicloop_*.dump' -type f | sort | head -n -14 | xargs -r rm --
echo "$(date -u +%FT%TZ) saved $file ($(du -h "$file" | cut -f1))"
