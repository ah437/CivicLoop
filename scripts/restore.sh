#!/usr/bin/env bash
# Replaces the Compose database with a backup, then starts everything again.
#   ./scripts/restore.sh backups/civicloop_2026-12-20T071500Z.dump
set -euo pipefail
cd "$(dirname "$0")/.."
file="${1:?give the backup file}"
[[ -s "$file" ]] || { echo "no such backup: $file" >&2; exit 1; }
if [[ "${CONFIRM:-}" != yes ]]; then
    read -r -p "This deletes the current database. Type yes to go on: " answer
    [[ "$answer" == yes ]] || { echo "nothing was changed"; exit 1; }
fi
started=$SECONDS
docker compose stop api worker simulators web 2> /dev/null || true
docker compose up -d --wait db
docker compose exec -T db psql -qU postgres -c 'DROP DATABASE IF EXISTS civicloop WITH (FORCE)' -c 'CREATE DATABASE civicloop'
# The access groups belong to the server, not to the database, so a new server lacks them.
docker compose exec -T db psql -qU postgres <<'SQL'
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cl_app')    THEN CREATE ROLE cl_app NOLOGIN;    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cl_report') THEN CREATE ROLE cl_report NOLOGIN; END IF;
END $$;
SQL
docker compose exec -T db pg_restore -U postgres --no-owner --exit-on-error --dbname=civicloop < "$file"
docker compose up -d --wait
echo "restored $file in $((SECONDS - started)) s"
docker compose exec -T db psql -U postgres civicloop -Atc \
    "SELECT 'requests: ' || count(*) || ', newest: ' || coalesce(max(created_at)::text, 'none') FROM core.request"
