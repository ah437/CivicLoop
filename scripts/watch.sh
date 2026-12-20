#!/usr/bin/env bash
# Run every 5 minutes by cron. Writes one line, and calls ALERT_WEBHOOK when something is wrong.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
# shellcheck disable=SC1091
[[ -f .env ]] && { set -a; . ./.env; set +a; }
url="${WATCH_URL:-http://localhost:${HTTP_PORT:-8080}}"
problems=()
status=$(curl --silent --output /dev/null --max-time 10 --write-out '%{http_code}' "$url/readyz") || true
[[ "$status" == 200 ]] || problems+=("$url/readyz answered $status")
used=$(df --output=pcent / | tail -1 | tr -dc 0-9)
(( used < 85 )) || problems+=("disk is $used% full")
newest=$(find backups -name '*.dump' -mmin -1560 2> /dev/null | head -1)
[[ -n "$newest" || "${WATCH_BACKUPS:-yes}" != yes ]] || problems+=("no backup in the last 26 hours")

if (( ${#problems[@]} == 0 )); then echo "$(date -u +%FT%TZ) ok"; exit 0; fi
text="CivicLoop: $(IFS=';'; echo "${problems[*]}")"
echo "$(date -u +%FT%TZ) ALERT $text"
if [[ -n "${ALERT_WEBHOOK:-}" ]]; then
    curl --silent --show-error --max-time 10 -H 'Content-Type: application/json' -d "{\"text\": \"$text\"}" "$ALERT_WEBHOOK" > /dev/null
fi
exit 1
