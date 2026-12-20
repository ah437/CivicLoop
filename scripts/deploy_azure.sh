#!/usr/bin/env bash
# Run on the Azure server, in /opt/civicloop, after the first copy of the code is there.
#   ./scripts/deploy_azure.sh <vault name> <database host> <web address> <email for the certificate>
# Reads secrets from Key Vault with the server's own identity. Writes them to .env, readable only by you.
set -euo pipefail
cd "$(dirname "$0")/.."
vault="${1:?vault name}" db_host="${2:?database host}" address="${3:?web address}" email="${4:?email}"
umask 077

echo "waiting for the first-start setup to finish"
# 2 means it finished with warnings, which is fine
cloud-init status --wait > /dev/null || [[ $? -eq 2 ]] || { echo "first-start setup failed; see /var/log/cloud-init-output.log" >&2; exit 1; }

secret() {
    local token
    token=$(curl -sf -H Metadata:true "http://169.254.169.254/metadata/identity/oauth2/token?api-version=2018-02-01&resource=https://vault.azure.net" | jq -r .access_token)
    curl -sf -H "Authorization: Bearer $token" "https://$vault.vault.azure.net/secrets/$1?api-version=7.4" | jq -r .value
}

if [[ ! -f .env ]]; then
    python3 scripts/make_env.py
    sed -i "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$(secret POSTGRES-PASSWORD)|; s|^SECURE_COOKIES=.*|SECURE_COOKIES=true|" .env
    admin=$(grep ^POSTGRES_PASSWORD= .env | cut -d= -f2-)
    printf 'BACKUP_DATABASE_URL=postgresql://civicadmin:%s@%s:5432/civicloop?sslmode=require\n' "$admin" "$db_host" >> .env
    printf 'DB_HOST=%s\nDB_ADMIN=civicadmin\nDB_SSLMODE=require\nWATCH_URL=https://%s\n' "$db_host" "$address" >> .env
fi
if ! sudo test -f /etc/letsencrypt/live/civicloop/fullchain.pem; then
    sudo certbot certonly --standalone --non-interactive --agree-tos --cert-name civicloop -m "$email" -d "$address"
fi
compose=(docker compose -f compose.yaml -f compose.azure.yaml)
"${compose[@]}" up -d --build --wait --remove-orphans
# The first certificate came from a temporary web server on port 80. Nginx has that port now,
# so renewals go through it, and it loads the new certificate afterwards.
if ! sudo grep -q webroot /etc/letsencrypt/renewal/civicloop.conf; then
    sudo certbot reconfigure --non-interactive --cert-name civicloop --webroot -w /var/www/certbot \
        --deploy-hook "docker exec civicloop-web-1 nginx -s reload"
fi
curl -sf --retry 12 --retry-delay 5 --retry-all-errors "https://$address/readyz" && echo " https://$address is up"
