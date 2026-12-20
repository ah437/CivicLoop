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

Deployed and running since 20 December 2026. From [Azure Cloud Shell](https://shell.azure.com), with nothing to install:

```bash
git clone https://github.com/ah437/CivicLoop.git && cd CivicLoop
./scripts/azure_up.sh plan  northcentralus you@example.com    # shows the 14 resources, creates nothing
./scripts/azure_up.sh apply northcentralus you@example.com    # about 10 minutes, then it checks itself
```

`apply` creates the resources from [`main.bicep`](../infra/azure/main.bicep), sets up the server through `az vm run-command` (so SSH stays closed), gets a certificate, and starts everything. Then it checks from outside that HTTPS works, the demo finishes, only ports 80 and 443 answer, and the database has no public address. `./scripts/azure_up.sh check` repeats those checks, and `server` sets up the server again without touching anything else.

| Good to know | |
|---|---|
| **Region** | Student subscriptions allow only some regions. `az policy assignment list` shows which. CivicLoop runs in North Central US |
| **Cost** | About US$35 to 40 a month at list prices, before any free-tier allowance. Server, DB and disk are most of it |
| **Memory** | The server has 1 GB. It runs fine, and swap covers the image build |
| **Monthly** | `./scripts/restore_check.sh` on the server proves the newest backup restores. `./scripts/access-review.ps1` lists who has access |

```bash
az group delete -n civicloop      # removes everything and stops the bill
```

## Refreshing the city data

**Actions**, **City data**, **Run workflow** downloads Toronto's file and counts it. Drop the result in `data/`, then update the hash and row count in [`data/sources.json`](../data/sources.json). The loader refuses any file that doesn't match.

---

Next: [Project status](status.md)
