<p align="center">
  <img src="docs/images/banner.svg" alt="CivicLoop: when a 311 request closes, the resident should know why" width="100%">
</p>

<p align="center">
  <a href="https://civicloop-4zjzla.northcentralus.cloudapp.azure.com"><img src="https://img.shields.io/badge/live_demo-Azure-f0b429?logo=microsoftazure&logoColor=white" alt="Live demo on Azure"></a>
  <a href="https://github.com/ah437/CivicLoop/actions/workflows/ci.yml"><img src="https://github.com/ah437/CivicLoop/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <img src="https://img.shields.io/badge/Python-3.13-141c4a?logo=python&logoColor=white" alt="Python 3.13">
  <img src="https://img.shields.io/badge/FastAPI-141c4a?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/PostgreSQL-16-141c4a?logo=postgresql&logoColor=white" alt="PostgreSQL 16">
  <img src="https://img.shields.io/badge/Docker-Compose-141c4a?logo=docker&logoColor=white" alt="Docker Compose">
  <img src="https://img.shields.io/badge/tests-147-176b3a" alt="147 tests">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-56608a" alt="MIT licence"></a>
</p>

<p align="center">
  <a href="https://civicloop-4zjzla.northcentralus.cloudapp.azure.com"><b>Live demo</b></a> &nbsp;|&nbsp;
  <a href="#what-is-toronto-311"><b>Toronto 311</b></a> &nbsp;|&nbsp;
  <a href="#the-problem"><b>Problem</b></a> &nbsp;|&nbsp;
  <a href="#how-it-works"><b>How it works</b></a> &nbsp;|&nbsp;
  <a href="#architecture"><b>Architecture</b></a> &nbsp;|&nbsp;
  <a href="#the-app"><b>Screenshots</b></a> &nbsp;|&nbsp;
  <a href="#quick-start"><b>Quick start</b></a> &nbsp;|&nbsp;
  <a href="docs/README.md"><b>Docs</b></a>
</p>

## What is CivicLoop?

When a resident reports a problem to their city, the report often has to pass through more than one system before anyone fixes it. CivicLoop keeps that request in sync from start to finish, and makes sure the resident finds out how it ended.

It's an integration service between two systems: Salesforce, where the report comes in, and ServiceNow, where the crew gets its work order. It runs out of the box against simulated copies of both, with made-up requests and real public 311 statistics.

## What is Toronto 311?

311 is the City of Toronto's front door for anything that isn't an emergency. Instead of working out which department looks after potholes, you contact 311 and they pass it on. It runs 24/7, in more than 180 languages. Emergencies still go to 911.

People use it to ask questions ("when does my library open?") and to open **service requests**, which is when the City needs to go and do something. These teams received the most in the City's 2025 open data:

| City team | Requests in 2025 | What people ask for |
|---|---:|---|
| **Solid Waste Management** | 170,443 | Missed garbage pickup, broken bins, furniture left at the curb |
| **Transportation** | 130,056 | Potholes, snow on sidewalks, broken traffic signals |
| **Licensing and Standards** | 117,630 | Noise, property standards, injured wildlife |
| **Toronto Water** | 36,839 | Blocked sewer lines, turning water off or on |
| **Environment, Climate and Forestry** | 36,174 | Tree pruning, cleanup after a tree comes down |

**How a request works**

1. You report the problem by phone, on the website, in the 311 app, or at a counter in person.
2. You get a reference number.
3. 311 sends the request to the team responsible, and they deal with it.
4. You check the status online or by phone with that number, or opt in to email or text updates.

<sub>Sources: [311 FAQ](https://www.toronto.ca/home/311-toronto-at-your-service/311-frequently-asked-questions/), [311 communications report, June 2026](https://www.toronto.ca/legdocs/mmis/2026/cc/bgrd/backgroundfile-288660.pdf) and [City of Toronto open data](docs/business/README.md#the-problem), counted by this project.</sub>

## The problem

Report a missed garbage bin in Toronto and the request might end up as **Cancelled**. Did a crew come? Was it a duplicate? Should you report it again? The public record doesn't say.

<p align="center"><img src="docs/images/problem.svg" alt="The public record shows only the status Cancelled. CivicLoop shows what happened, a note from the team, and what to do next" width="100%"></p>

That isn't rare. Toronto's 2025 file has 500,269 requests, and **51,669 of them were cancelled, with no reason in the data**. It happens in every ward.

<p align="center"><img src="docs/images/cancelled-by-ward.svg" alt="Map of Toronto's 25 wards. The share of requests cancelled runs from 8 to 13 percent" width="86%"></p>

Vancouver publishes a closing reason, so it can be done. Toronto has said it's working on this too: a [June 2026 City report](https://www.toronto.ca/legdocs/mmis/2026/cc/bgrd/backgroundfile-288660.pdf) plans clearer outcomes for every request by the end of 2027. CivicLoop explores what the systems underneath would need to do to make that possible.

## How CivicLoop builds on 311

CivicLoop takes the 311 idea, one place to report and one number to track, and works on the part residents don't see: what happens between the report and the answer.

| Area | What it does |
|---|---|
| **Digital workflow** | A request can't be closed without an outcome. The resident gets a plain explanation and a next step, not just a status. |
| **Request management** | One reference number for the whole life of the request, even if it changes teams. Repeat reports of the same problem are linked. |
| **Systems integration** | Intake and field work stay in sync, even when messages are lost, repeated or late. |
| **Automation** | Routing, retries and duplicate checks run on their own. A person steps in only when the rules can't decide or a message keeps failing. |
| **Operational visibility** | Staff can see what's stuck and why, fix it, and trace any request through both systems. |

[Try it live](https://civicloop-4zjzla.northcentralus.cloudapp.azure.com), or watch one request that went to the wrong team first. You see it from three sides: what the resident sees, what the business rules decided, and every message the software sent.

<p align="center"><img src="docs/images/demo.gif" alt="Demo: a report goes to the wrong team, gets moved, and closes with the same reference number" width="100%"></p>

## How it works

<p align="center"><img src="docs/images/journey.svg" alt="Four steps: report in Salesforce, route in CivicLoop, work in ServiceNow, answer back to the resident" width="100%"></p>

The happy path is easy. Most of the work went into the other four:

| What happens | What CivicLoop does |
|---|---|
| **The crew can't do the job** | Won't close the request until the crew picks a reason. The resident gets that reason and a next step. |
| **Two people report the same thing** | Links the reports, sends one crew, and answers both people. |
| **It goes to the wrong team** | Opens a new work order for the right team. The reference number stays the same. |
| **ServiceNow goes down** | Holds the message and retries with backoff. If six tries fail, it stops and flags an operator. |

All of these are in the demo. The exact rules are in the [decision tables](docs/business/decision-tables.md).

## Architecture

<p align="center"><img src="web/assets/architecture.svg" alt="Architecture diagram: Salesforce, the CivicLoop API, PostgreSQL, the worker, ServiceNow, the web UI, Power BI and the simulators" width="100%"></p>

The hard part of syncing two systems isn't sending a message. It's what happens when a reply gets lost, or the same message shows up twice, or updates arrive in the wrong order.

CivicLoop handles that with an **inbox and outbox** in PostgreSQL. An incoming event, the change it causes and the messages that need to go out are all saved in [one DB transaction](src/civicloop/service.py), so they either all happen or none do. A separate [worker](src/civicloop/outbox.py) then delivers the outgoing messages, in order, and retries the ones that fail.

Every message has an ID and every work-order update has a sequence number. That makes repeats and late arrivals safe to ignore.

<p align="center"><img src="docs/images/outage.svg" alt="ServiceNow is down for three tries. The fourth works, and only one work order is created" width="100%"></p>

### Does it hold up?

The [failure test](tests/test_failure.py) pushes 2,000 requests through the real service while messages repeat, arrive out of order, and 30% of outgoing calls fail. Half of those fail *after* the other system has already saved the work, which is the nasty case. The same traffic also goes through a simple "apply it and retry" design for comparison.

<p align="center"><img src="web/assets/results.svg" alt="Requests left in the wrong state out of 2,000. Simple design: 419, 438, 452. CivicLoop: 0, 0, 0" width="100%"></p>

| | Target | Measured |
|---|---|---|
| Lost updates or duplicate work orders | 0 | 0 across 6,000 requests |
| Updates delivered within 60 seconds | 95% at 20 reports/min | 100% at 120 reports/min |
| Recovery after losing the database | Under 60 minutes | 21 seconds, from backup to running |

These ran on a dev machine and on GitHub's runners, against the simulators. [Testing](docs/architecture/testing.md) covers the method and its limits.

## The app

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/images/screen-demo.png" alt="Demo page: the message route and the three copies of a request"><br><b>Demo</b><br>Five situations, run live. One request seen by the resident, the team and the system.</td>
    <td width="50%" valign="top"><img src="docs/images/screen-operations.png" alt="Operations page with one stopped message"><br><b>Operations</b><br>Stopped messages with the cause, plus replay, skip, search by trace ID, and a check that both systems agree.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/images/screen-real-data.png" alt="Real data page with a map of Toronto's wards"><br><b>Real data</b><br>How 500,269 real Toronto requests ended, by type and by ward.</td>
    <td width="50%" valign="top"><img src="docs/images/screen-how-it-works.png" alt="How it works page with the architecture diagram"><br><b>How it works</b><br>The design, the guarantees and the limits, for people who won't read the docs.</td>
  </tr>
</table>

### Power BI report

Four pages on top of the same DB: delivery performance, what people understood, how the rules compare, and a drill-through to any single request. [More on the report](docs/operations/power-bi.md).

<p align="center"><a href="docs/operations/power-bi.md"><img src="docs/images/power-bi-operations.png" alt="Power BI report: 99.0% of messages sent on time, 6 stopped, 87 recovered without help" width="100%"></a></p>

## Tech stack

| Layer | What's used |
|---|---|
| **Backend** | Python 3.13, FastAPI, Pydantic, psycopg 3 |
| **Data** | PostgreSQL 16 with triggers, partial indexes and separate roles. Plain SQL migrations |
| **Integrations** | Salesforce REST API, ServiceNow Table API, OAuth 2.0 client credentials |
| **Frontend** | HTML, CSS and JavaScript modules. No framework and no build step |
| **Infrastructure** | Docker Compose, Nginx, Azure (Bicep, VM, PostgreSQL Flexible Server, Key Vault, Monitor), Bash, PowerShell |
| **Quality** | pytest, Playwright, ruff, mypy, GitHub Actions |
| **Reporting** | Power BI project files over read-only SQL views |

## Quick start

You'll need Docker and Python 3. No accounts or API keys.

```bash
git clone https://github.com/ah437/CivicLoop.git
cd CivicLoop
python3 scripts/make_env.py      # writes .env with random secrets
docker compose up --build
```

Open **http://localhost:8080**. To get into the operations page, sign in as `operator` with the `CONSOLE_PASSWORD` from your `.env`.

CI runs these same steps on a clean machine for every push, so they should just work. If you'd rather skip Docker, or want to set up Azure or Power BI, see [Getting started](docs/getting-started.md).

<details>
<summary><b>Project layout</b></summary>

```
src/civicloop/       the service: API, business rules, worker, integrations
src/simulators/      stand-ins for Salesforce and ServiceNow that can fail on demand
db/migrations/       tables, constraints, triggers, roles and reporting views
web/                 the UI
tests/               147 tests, including the failure test
integrations/        config for real Salesforce and ServiceNow accounts
powerbi/             the report and its data model, as text files
infra/               Nginx and Azure
scripts/             setup, backup, restore, load test and failure drills
design/              logo, colours and the code that draws every diagram
docs/                everything else
```
</details>

## Project status

| Part | Status |
|---|---|
| **Service, API, worker and UI** | Working. 147 tests on every push, including one with 30% of calls failing |
| **Docker, backup and restore** | Working. CI does it from a clean machine every time |
| **Power BI report** | Working. Opened and checked in Power BI Desktop against the raw data |
| **Salesforce** | Client, Apex and metadata are written. Next: connect a real org |
| **ServiceNow** | Client is written, and both scripts are tested in Node. Next: connect a real instance |
| **Azure** | Running at [civicloop-4zjzla.northcentralus.cloudapp.azure.com](https://civicloop-4zjzla.northcentralus.cloudapp.azure.com). Deployed with one command, and checked from outside |
| **User testing** | The [online test](docs/product/wording-test.md) is built. Next: real people |

[Full status](docs/status.md), including what's simulated. There's also a note on [how this was built](docs/how-this-was-built.md), including the AI assistance.

## About this project

CivicLoop is an independent portfolio project inspired by 311 Toronto. It isn't affiliated with or endorsed by the City of Toronto. To report a real problem, use [311 Toronto](https://www.toronto.ca/home/311-toronto-at-your-service/).

The code is [MIT](LICENSE). City data contains information licensed under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/) and the [Open Government Licence – Vancouver](https://opendata.vancouver.ca/pages/licence/).

CivicLoop's name, logo and design are its own. The City's logo and 311 marks are [deliberately not used](docs/brand.md#why-theres-no-city-logo).
