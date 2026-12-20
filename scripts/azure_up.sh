#!/usr/bin/env bash
# Deploys CivicLoop to Azure from Azure Cloud Shell, or anywhere with the Azure CLI.
#
#   ./scripts/azure_up.sh plan  <region> <alert email>    shows what would be created, changes nothing
#   ./scripts/azure_up.sh apply <region> <alert email>    creates it, sets up the server, checks it works
#   ./scripts/azure_up.sh server <alert email>            sets up or updates the server only
#   ./scripts/azure_up.sh check                           checks a running deployment again
#
# Student subscriptions only allow a few regions: az policy assignment list shows which.
# The server is set up through `az vm run-command`, so SSH can stay closed.
set -euo pipefail
cd "$(dirname "$0")/.."
group="${RESOURCE_GROUP:-civicloop}"
step="${1:?plan, apply or check}"

outputs() { az deployment group show -g "$group" -n main --query "properties.outputs.$1.value" -o tsv; }

check() {
    local address
    address=$(outputs address)
    echo "== https://$address"
    curl -fsS --max-time 15 "https://$address/readyz" && echo
    curl -fsS --max-time 15 -o /dev/null -w 'home page: %{http_code}\n' "https://$address/"
    curl -sS --max-time 15 -o /dev/null -w 'plain http: %{http_code} (should redirect)\n' "http://$address/"
    run=$(curl -fsS "https://$address/public/v1/demo-runs" -H 'Content-Type: application/json' -d '{"scenario":"wrong-division"}' | jq -r .run_id)
    for _ in $(seq 40); do
        sleep 1
        curl -fsS "https://$address/public/v1/demo-runs/$run" > /tmp/run.json
        jq -e .finished /tmp/run.json > /dev/null && break
    done
    jq -r '"demo finished: \(.finished), handovers: \(.requests[0].process.handovers), outcome: \(.requests[0].process.outcome)"' /tmp/run.json
    echo "== ports open to the internet (only 80 and 443 should answer)"
    for port in 22 5432 8000 8100; do
        if timeout 4 bash -c "</dev/tcp/$address/$port" 2> /dev/null; then echo "$port OPEN"; else echo "$port closed"; fi
    done
    echo "== the database has no public address"
    az postgres flexible-server show -g "$group" -n "$(outputs databaseHost | cut -d. -f1)" --query network.publicNetworkAccess -o tsv
}

server() {
    local vault db address
    vault=$(outputs vaultName) db=$(outputs databaseHost) address=$(outputs address)
    # Runs on the server as root. The same steps as docs/getting-started.md, without SSH.
    az vm run-command invoke -g "$group" -n civicloop-vm --command-id RunShellScript --query 'value[0].message' -o tsv --scripts "
        set -e
        cloud-init status --wait > /dev/null || [ \$? -eq 2 ]
        [ -d /opt/civicloop/.git ] || sudo -u azureuser git clone -q https://github.com/ah437/CivicLoop.git /opt/civicloop
        cd /opt/civicloop && sudo -u azureuser git fetch -q && sudo -u azureuser git checkout -q '${BRANCH:-main}' && sudo -u azureuser git pull -q
        sudo -u azureuser ./scripts/deploy_azure.sh '$vault' '$db' '$address' '$1' 2>&1 | grep -v '^#' | tail -25"
}

if [[ "$step" == check ]]; then check; exit; fi
if [[ "$step" == server ]]; then server "${2:?email}"; check; exit; fi
region="${2:?region, such as northcentralus}" email="${3:?email for alerts and the certificate}"

[[ -f ~/.ssh/civicloop.pub ]] || ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/civicloop -C civicloop
export SSH_PUBLIC_KEY ALERT_EMAIL="$email" ADMIN_ADDRESS="${ADMIN_ADDRESS:-192.0.2.1/32}"   # a documentation address: SSH is closed
SSH_PUBLIC_KEY=$(cat ~/.ssh/civicloop.pub)
export DATABASE_PASSWORD="${DATABASE_PASSWORD:-$(openssl rand -hex 20)}"
az group create -n "$group" -l "$region" --tags project="CivicLoop 311" -o none

if [[ "$step" == plan ]]; then
    az deployment group what-if -g "$group" -n main -f infra/azure/main.bicep -p infra/azure/main.bicepparam --result-format ResourceIdOnly
    exit
fi

az deployment group create -g "$group" -n main -f infra/azure/main.bicep -p infra/azure/main.bicepparam -o none
echo "created: $(outputs address)"
server "$email"
check
