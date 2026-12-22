# CivicLoop

An integration service that keeps 311 service requests in sync between Salesforce (where residents report problems) and ServiceNow (where crews get work orders), and makes sure every closed request tells the resident why.

Built with FastAPI and PostgreSQL, deployed on Azure, and inspired by Toronto 311.

<p>
  <a href="https://civicloop-4zjzla.northcentralus.cloudapp.azure.com"><img src="https://img.shields.io/badge/live_demo-Azure-f0b429?logo=microsoftazure&logoColor=white" alt="Live demo on Azure"></a>
  <a href="https://github.com/ah437/CivicLoop/actions/workflows/ci.yml"><img src="https://github.com/ah437/CivicLoop/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <img src="https://img.shields.io/badge/Python-3.13-141c4a?logo=python&logoColor=white" alt="Python 3.13">
  <img src="https://img.shields.io/badge/PostgreSQL-16-141c4a?logo=postgresql&logoColor=white" alt="PostgreSQL 16">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-56608a" alt="MIT licence"></a>
</p>

**[Live demo](https://civicloop-4zjzla.northcentralus.cloudapp.azure.com)** | [Quick start](#quick-start) | [Docs](docs/README.md)

<img src="docs/images/demo.gif" alt="Demo: a report goes to the wrong team, gets moved, and closes with the same reference number" width="100%">

## Why

Toronto's 311 takes non-emergency requests like missed garbage pickups, potholes and noise complaints, and passes them to the right City team. In the City's 2025 open data, 51,669 of 500,269 requests closed as **Cancelled** with no reason given. Did a crew come? Was it a duplicate? Should you report it again? The public record doesn't say.

Vancouver already publishes a closing reason, and a [June 2026 City report](https://www.toronto.ca/legdocs/mmis/2026/cc/bgrd/backgroundfile-288660.pdf) plans clearer outcomes for Toronto by the end of 2027. CivicLoop looks at the systems side of that: keeping intake and field work in sync so a request can't close without an outcome.

## Features

- **Two-way sync.** A new Salesforce case becomes a ServiceNow work order, and crew updates flow back to the case.
- **No closing without a reason.** The crew has to pick an outcome. The resident gets a plain explanation and a next step.
- **Duplicates.** Reports of the same type at the same place within 14 days are linked: one crew, and both people get an answer.
- **Rerouting.** If a request goes to the wrong team, a new work order opens for the right one and the reference number stays the same.
- **Outages.** Failed calls retry with backoff. After 6 failures the message is parked for an operator.
- **Ops console.** See stuck messages and why, replay or skip them, search by trace ID, and check that both systems agree.
- **Power BI report.** Delivery times, outcomes and a drill-through to any single request, built on read-only SQL views.

The full rules are in the [decision tables](docs/business/decision-tables.md).

## How it works

<img src="web/assets/architecture.svg" alt="Architecture diagram: Salesforce, the CivicLoop API, PostgreSQL, the worker, ServiceNow, the web UI, Power BI and the simulators" width="100%">

Sending a message between two systems is easy. The hard part is lost replies, duplicate deliveries and updates that arrive out of order.

- **Inbox/outbox in Postgres.** The incoming event, the change it causes and any outgoing messages are saved in [one DB transaction](src/civicloop/service.py), so it's all or nothing.
- **Worker.** A separate [worker](src/civicloop/outbox.py) sends the outbox in order and retries failures.
- **Idempotency.** Every message has an ID and every work-order update has a sequence number, so repeats and late arrivals are ignored. Before creating a work order, the worker checks whether ServiceNow already has it, in case a lost reply hid a create that worked.
- **Auth.** Salesforce and ServiceNow sign in with OAuth 2.0 client credentials, and each token only carries the scopes it needs.
- **Simulators.** Local stand-ins for Salesforce and ServiceNow that can fail on demand, so the whole thing runs without any accounts.

## Testing

147 tests run in CI on every push. The main one is the [failure test](tests/test_failure.py): 2,000 requests go through the real service while messages repeat, arrive out of order, and 30% of outgoing calls fail, half of them *after* the other system already saved the change. The same traffic also goes through a simple "apply and retry" design for comparison.

| Check | Target | Result |
|---|---|---|
| Lost updates or duplicate work orders | 0 | 0 across 6,000 requests (simple design: 419 to 452 per 2,000) |
| Updates delivered within 60 s | 95% at 20 reports/min | 100% at 120 reports/min |
| Recovery after losing the DB | Under 60 min | 21 s from backup to running |
| ServiceNow outage on the Azure deployment | Recovers on its own | Flagged in 1 s, request closed 63 s after the fault |

The first three ran against the simulators. See [Testing](docs/architecture/testing.md) and [Incidents and drills](docs/operations/incidents.md) for the details.

<details>
<summary><b>Screenshots</b></summary>

| | |
|---|---|
| <img src="docs/images/screen-demo.png" alt="Demo page"><br>**Demo:** five scenarios, each shown from the resident's, the team's and the system's side | <img src="docs/images/screen-operations.png" alt="Operations page with one stopped message"><br>**Operations:** stopped messages, replay, skip and trace search |
| <img src="docs/images/screen-real-data.png" alt="Real data page with a map of Toronto's wards"><br>**Real data:** how 500,269 Toronto requests ended, by type and ward | <img src="docs/images/power-bi-operations.png" alt="Power BI report, operations page"><br>**Power BI:** delivery performance. [More on the report](docs/operations/power-bi.md) |

</details>

## Tech stack

| | |
|---|---|
| **Backend** | Python 3.13, FastAPI, Pydantic, psycopg 3 |
| **DB** | PostgreSQL 16 (triggers, partial indexes, separate roles), plain SQL migrations |
| **Integrations** | Salesforce REST API, ServiceNow Table API, OAuth 2.0 |
| **Frontend** | HTML, CSS and vanilla JS, no build step |
| **Infra** | Docker Compose, Nginx, Azure (Bicep, VM, PostgreSQL Flexible Server, Key Vault, Monitor) |
| **CI/CD and testing** | GitHub Actions, pytest, Playwright, ruff, mypy |
| **Reporting** | Power BI (PBIP project files) |

## Quick start

You need Docker and Python 3. No accounts or API keys.

```bash
git clone https://github.com/ah437/CivicLoop.git
cd CivicLoop
python3 scripts/make_env.py      # writes .env with random secrets
docker compose up --build
```

Open http://localhost:8080. For the ops page, sign in as `operator` with the `CONSOLE_PASSWORD` from `.env`.

CI runs these exact steps on a clean machine. To run without Docker, deploy to Azure or open the Power BI report, see [Getting started](docs/getting-started.md).

<details>
<summary><b>Project layout</b></summary>

```
src/civicloop/       API, business rules, worker, integrations
src/simulators/      Salesforce and ServiceNow stand-ins that can fail on demand
db/migrations/       tables, constraints, triggers, roles and reporting views
web/                 the UI
tests/               unit, integration, browser and failure tests
integrations/        config for real Salesforce and ServiceNow accounts
powerbi/             the report and its data model, as text files
infra/               Nginx and Azure (Bicep)
scripts/             setup, backup, restore, load test and failure drills
design/              logo, colours and the code that draws the diagrams
docs/                everything else
```
</details>

## Status

| Part | Status |
|---|---|
| Service, API, worker, UI | Working, tested in CI |
| Docker, backup and restore | Working, tested in CI from a clean machine |
| Azure | [Live](https://civicloop-4zjzla.northcentralus.cloudapp.azure.com), deployed with one script and checked from outside |
| Power BI | Opened in Power BI Desktop and checked against the raw data |
| Salesforce | Client, Apex and metadata written. Not connected to a real org yet |
| ServiceNow | Client and scripts written and tested locally. Not connected to a real instance yet |
| User testing | [Online wording test](docs/product/wording-test.md) is built. No real participants yet |

The code, test results and city statistics are real. Every request, crew and resident is simulated, and so are Salesforce and ServiceNow in the demo. More in [Project status](docs/status.md).

## Docs

- [Architecture](docs/architecture/README.md) and [technical decisions](docs/architecture/decisions.md)
- [Business analysis](docs/business/README.md): requirements, decision tables, fit-gap, traceability
- [Product](docs/product/README.md): user stories, roadmap, wording test
- [Operations](docs/operations/README.md): runbook, incidents, security, Power BI

## About

An independent student project. It isn't affiliated with or endorsed by the City of Toronto, and doesn't use the City's logo or 311 marks. To report a real problem, use [311 Toronto](https://www.toronto.ca/home/311-toronto-at-your-service/).

Built with AI assistance; [how this was built](docs/how-this-was-built.md) explains the split. Code is [MIT](LICENSE). City data is used under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/) and the [Open Government Licence – Vancouver](https://opendata.vancouver.ca/pages/licence/).
