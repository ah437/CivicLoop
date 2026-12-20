# Setup

## Run it with Docker

Needs Docker with Compose, and Python 3 for one small script. This path is tested on every change.

```bash
python3 scripts/make_env.py
docker compose up --build
```

Open <http://localhost:8080>. The password for the operations page is the `CONSOLE_PASSWORD` line in `.env`.

| To | Do |
|---|---|
| Use another port | Set `HTTP_PORT` in `.env` |
| Stop | `docker compose down` |
| Start again from nothing | `docker compose down --volumes` |
| See what is happening | `docker compose logs -f api worker` |

## Run it without Docker

Needs Python 3.12 or newer and PostgreSQL 16 or newer. Use a database you can throw away.

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
python scripts/make_env.py
createdb civicloop
ADMIN_DATABASE_URL=postgresql://postgres:<password>@localhost:5432/civicloop python scripts/run_local.py
```

Open <http://localhost:8000>. On Windows, activate with `.venv\Scripts\activate` and set the variable on its own line first.

## Put the demonstration on the web for free

The website can run without the service by playing saved runs.

1. On GitHub: **Settings**, **Pages**, **Source: GitHub Actions**.
2. **Actions**, **Website**, **Run workflow**.

The pages say clearly that these are saved runs. To record new ones, start the project and run `python scripts/record_demos.py http://localhost:8000`.

## Open the Power BI report

See [Power BI](power-bi.md). It needs Windows and the free Power BI Desktop, but no database.

## Put the service on Azure

**Not yet deployed.** The definition compiles, and that is all that has been checked. Expect to fix something. Check current prices and your student offer before you start, and delete the resource group when you are done.

You need the Azure CLI, an SSH key and a subscription.

```bash
az group create -n civicloop -l canadacentral
export ADMIN_ADDRESS="$(curl -s https://api.ipify.org)/32" SSH_PUBLIC_KEY="$(cat ~/.ssh/id_ed25519.pub)"
export ALERT_EMAIL=you@example.com DATABASE_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_hex(20))')"
az deployment group what-if -g civicloop -f infra/azure/main.bicep -p infra/azure/main.bicepparam   # look before you create
az deployment group create  -g civicloop -f infra/azure/main.bicep -p infra/azure/main.bicepparam --query properties.outputs
```

Then, on the server (`ssh azureuser@<address>`):

```bash
git clone https://github.com/ah437/CivicLoop.git /opt/civicloop && cd /opt/civicloop
./scripts/deploy_azure.sh <vaultName> <databaseHost> <address> you@example.com
```

When it works: check from outside that only ports 80 and 443 answer, run a drill, restore a backup on your laptop, and add what you learned to [incidents](technical/incidents.md).

```bash
az group delete -n civicloop      # removes everything, and stops the cost
```

## Connect real Salesforce and ServiceNow

Both offer free developer accounts. Follow [Salesforce](technical/integration-salesforce.md#connect-a-real-org) and [ServiceNow](technical/integration-servicenow.md#connect-a-real-instance). Connect one at a time, and keep the other simulated. Then set `DEMO_MODE=false`, because the five scenarios need both simulators.

## Refresh the city data

**Actions**, **City data**, **Run workflow** downloads Toronto's file and counts it. Put the result in `data/`, and update the fingerprint and row count in [`data/sources.json`](../data/sources.json). The loader refuses a file that does not match.
