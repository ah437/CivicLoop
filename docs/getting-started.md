[Docs](README.md) / **Getting started**

# Getting started

Pick the route that fits. The first one is what CI tests on every push.

| You want to | Go to | You'll need |
|---|---|---|
| Just see it run | [Docker](#with-docker) | Docker, Python 3 |
| Work on the code | [Without Docker](#without-docker) | Python 3.12+, PostgreSQL 16+ |
| Put the demo online for free | [GitHub Pages](#the-demo-on-github-pages) | A GitHub account |
| Open the report | [Power BI](operations/power-bi.md#opening-it) | Windows |
| Host the whole thing | [Azure](#azure) | An Azure subscription |
| Connect the real products | [Salesforce](integrations/salesforce.md#connect-a-real-org), [ServiceNow](integrations/servicenow.md#connect-a-real-instance) | Free developer accounts |

## With Docker

```bash
python3 scripts/make_env.py
docker compose up --build
```

Open <http://localhost:8080>. The operations password is the `CONSOLE_PASSWORD` line in `.env`.

| To | Run |
|---|---|
| Use a different port | Set `HTTP_PORT` in `.env` |
| Follow the logs | `docker compose logs -f api worker` |
| Stop | `docker compose down` |
| Wipe everything and start over | `docker compose down --volumes` |

## Without Docker

Use a DB you don't mind throwing away.

```bash
python3 -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e '.[dev]'
python scripts/make_env.py
createdb civicloop
export ADMIN_DATABASE_URL=postgresql://postgres:<password>@localhost:5432/civicloop
python scripts/run_local.py
```

Open <http://localhost:8000>. That one command runs the migrations, then starts the API, the worker and both simulators.

## The demo on GitHub Pages

The site can run without a backend by replaying saved runs, and it says so on the page.

1. On GitHub: **Settings**, **Pages**, **Source: GitHub Actions**.
2. **Actions**, **Website**, **Run workflow**.

To record fresh runs, start the app and run `python scripts/record_demos.py http://localhost:8000`.

## Azure

> [!WARNING]
> The Bicep compiles, but this has never been deployed. Expect to fix something. Check current pricing first, and delete the resource group when you're done.

From your machine, with the Azure CLI and an SSH key:

```bash
az group create -n civicloop -l northcentralus     # student subscriptions allow only a few regions; see below
export ADMIN_ADDRESS="$(curl -s https://api.ipify.org)/32" SSH_PUBLIC_KEY="$(cat ~/.ssh/id_ed25519.pub)"
export ALERT_EMAIL=you@example.com DATABASE_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_hex(20))')"

# look before you create
az deployment group what-if -g civicloop -f infra/azure/main.bicep -p infra/azure/main.bicepparam
az deployment group create  -g civicloop -f infra/azure/main.bicep -p infra/azure/main.bicepparam --query properties.outputs
```

Then on the server (`ssh azureuser@<address>`):

```bash
git clone https://github.com/ah437/CivicLoop.git /opt/civicloop && cd /opt/civicloop
./scripts/deploy_azure.sh <vaultName> <databaseHost> <address> you@example.com
```

Once it's up, check from outside that only ports 80 and 443 answer, run a drill, and restore a backup on your laptop. Anything you learn belongs in [incidents](operations/incidents.md).

```bash
az group delete -n civicloop      # removes everything and stops the bill
```

## Refreshing the city data

**Actions**, **City data**, **Run workflow** downloads Toronto's file and counts it. Drop the result in `data/`, then update the hash and row count in [`data/sources.json`](../data/sources.json). The loader refuses any file that doesn't match.

---

Next: [Project status](status.md)
