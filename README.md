<p align="center">
  <img src="docs/images/banner.gif" alt="CivicLoop: when a 311 request closes, the resident should know why. The film follows one missed-bin report: a resident sends it, CivicLoop routes it to the right team, a crew does the work, and the resident reads what happened" width="100%">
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

When you report a problem to the city, your request usually goes through a couple of different systems before someone actually fixes it. CivicLoop keeps that request in sync the whole way through, and makes sure you find out how it ended.

Under the hood it's an integration service between Salesforce, where the report comes in, and ServiceNow, where the crew gets the work order. Out of the box it runs against simulated versions of both, using made-up requests and real public 311 stats.

## What is Toronto 311?

311 is how you reach the City of Toronto for anything that isn't an emergency. You don't need to know which department handles potholes, you just contact 311 and they route it. It's open 24/7 and works in 180+ languages. Emergencies still go to 911.

People use it for questions ("when does my library open?") and for **service requests**, where the City actually has to go out and do something. Here are the teams that got the most requests in the City's 2025 open data:

| City team | Requests in 2025 | Common requests |
|---|---:|---|
| **Solid Waste Management** | 170,443 | Missed garbage pickup, broken bins, furniture left at the curb |
| **Transportation** | 130,056 | Potholes, snow on sidewalks, broken traffic signals |
| **Licensing and Standards** | 117,630 | Noise, property standards, injured wildlife |
| **Toronto Water** | 36,839 | Blocked sewer lines, turning water off or on |
| **Environment, Climate and Forestry** | 36,174 | Tree pruning, cleanup after a tree comes down |

**How a request works**

1. You report it by phone, online, in the 311 app, or in person at a counter.
2. You get a reference number.
3. 311 sends it to the team that owns it, and they handle it.
4. You can check the status online or by phone with your number, or sign up for email/text updates.

<sub>Sources: [311 FAQ](https://www.toronto.ca/home/311-toronto-at-your-service/311-frequently-asked-questions/), [311 communications report, June 2026](https://www.toronto.ca/legdocs/mmis/2026/cc/bgrd/backgroundfile-288660.pdf) and [City of Toronto open data](docs/business/README.md#the-problem). The counts are my own, from the open data.</sub>

## The problem

If you report a missed garbage bin in Toronto, your request might end up marked **Cancelled**, and that's all you get. You can't tell if a crew showed up, if it was flagged as a duplicate, or if you should report it again.

<p align="center"><img src="docs/images/problem.svg" alt="The public record shows only the status Cancelled. CivicLoop shows what happened, a note from the team, and what to do next" width="100%"></p>

This happens a lot. Toronto's 2025 file has 500,269 requests, and **51,669 were cancelled with no reason in the data**. It's spread across every ward, not just a few.

<p align="center"><img src="docs/images/cancelled-by-ward.svg" alt="Map of Toronto's 25 wards. The share of requests cancelled runs from 8 to 13 percent" width="86%"></p>

Vancouver already publishes a closing reason, so it's clearly doable. Toronto is working on it too: a [June 2026 City report](https://www.toronto.ca/legdocs/mmis/2026/cc/bgrd/backgroundfile-288660.pdf) plans clearer outcomes for every request by the end of 2027. CivicLoop is my attempt at working out what the systems behind 311 would need to do to support that.

## How CivicLoop builds on 311

311 already gives you one place to report and one number to track. CivicLoop focuses on the part residents never see, which is everything between the report and the answer.

| Area | What it does |
|---|---|
| **Digital workflow** | A request can't close without an outcome, so the resident gets a plain explanation and a next step instead of just a status. |
| **Request management** | One reference number for the whole request, even if it moves between teams. Repeat reports of the same problem get linked together. |
| **Systems integration** | Intake and field work stay in sync, even when messages get lost, repeated or arrive late. |
| **Automation** | Routing, retries and duplicate checks happen automatically. Someone only needs to step in when the rules can't decide or a message keeps failing. |
| **Operational visibility** | Staff can see what's stuck and why, fix it, and trace a request through both systems. |

You can [try it live](https://civicloop-4zjzla.northcentralus.cloudapp.azure.com), or watch the GIF below of a request that went to the wrong team first. It shows three views of the same request: what the resident sees, what the business rules decided, and every message the system sent.

<p align="center"><img src="docs/images/demo.gif" alt="Demo: a report goes to the wrong team, gets moved, and closes with the same reference number" width="100%"></p>

## How it works

<p align="center"><img src="docs/images/journey.svg" alt="Four steps: report in Salesforce, route in CivicLoop, work in ServiceNow, answer back to the resident" width="100%"></p>

When everything goes right it's pretty simple. Most of the work went into handling these four cases:

| What happens | What CivicLoop does |
|---|---|
| **The crew can't do the job** | The request can't close until the crew picks a reason. The resident gets that reason plus a next step. |
| **Two people report the same thing** | Links the reports, sends one crew, and answers both people. |
| **It goes to the wrong team** | Opens a new work order for the right team. The reference number doesn't change. |
| **ServiceNow goes down** | Holds the message and retries with backoff. After six failed tries it stops and flags an operator. |

You can run all of these in the demo. The exact rules are in the [decision tables](docs/business/decision-tables.md).

## Architecture

<p align="center"><img src="web/assets/architecture.svg" alt="Architecture diagram: Salesforce, the CivicLoop API, PostgreSQL, the worker, ServiceNow, the web UI, Power BI and the simulators" width="100%"></p>

Sending a message from one system to another isn't the hard part. The hard part is dealing with a reply that never comes back, the same message showing up twice, or updates arriving out of order.

To handle that, CivicLoop uses an **inbox and outbox** in PostgreSQL. The incoming event, whatever it changes, and the messages that need to go out are all saved in [one DB transaction](src/civicloop/service.py), so either all of it happens or none of it does. A separate [worker](src/civicloop/outbox.py) then sends the outgoing messages in order and retries any that fail.

Each message has an ID and each work-order update has a sequence number, so repeats and late arrivals can just be ignored.

<p align="center"><img src="docs/images/outage.svg" alt="ServiceNow is down for three tries. The fourth works, and only one work order is created" width="100%"></p>

### Does it hold up?

The [failure test](tests/test_failure.py) runs 2,000 requests through the real service while messages get repeated, arrive out of order, and 30% of outgoing calls fail. Half of those failures happen *after* the other system already saved the change, which is the tricky case. For comparison, the same traffic also runs through a simple "apply it and retry" design.

<p align="center"><img src="web/assets/results.svg" alt="Requests left in the wrong state out of 2,000. Simple design: 419, 438, 452. CivicLoop: 0, 0, 0" width="100%"></p>

| | Target | Result |
|---|---|---|
| Lost updates or duplicate work orders | 0 | 0 across 6,000 requests |
| Updates delivered within 60 seconds | 95% at 20 reports/min | 100% at 120 reports/min |
| Recovery after losing the DB | Under 60 minutes | 21 seconds, from backup to running |

These were run on a dev machine and on GitHub's runners, against the simulators. [Testing](docs/architecture/testing.md) goes into how they were run and what they don't cover.

## The app

<table>
  <tr>
    <td width="50%" valign="top"><img src="docs/images/screen-demo.png" alt="Demo page: the message route and the three copies of a request"><br><b>Demo</b><br>Run five scenarios live and see one request from the resident's, the team's and the system's side.</td>
    <td width="50%" valign="top"><img src="docs/images/screen-operations.png" alt="Operations page with one stopped message"><br><b>Operations</b><br>Stopped messages and why they stopped. You can replay, skip, search by trace ID, and check that both systems agree.</td>
  </tr>
  <tr>
    <td width="50%" valign="top"><img src="docs/images/screen-real-data.png" alt="Real data page with a map of Toronto's wards"><br><b>Real data</b><br>How 500,269 real Toronto requests ended, by type and by ward.</td>
    <td width="50%" valign="top"><img src="docs/images/screen-how-it-works.png" alt="How it works page with the architecture diagram"><br><b>How it works</b><br>The design, what it guarantees and where it falls short, without having to read the docs.</td>
  </tr>
</table>

### Power BI report

Four pages built on the same DB: delivery performance, what people understood, how the rules compare, and a drill-through to any single request. [More on the report](docs/operations/power-bi.md).

<p align="center"><a href="docs/operations/power-bi.md"><img src="docs/images/power-bi-operations.png" alt="Power BI report: 99.0% of messages sent on time, 6 stopped, 87 recovered without help" width="100%"></a></p>

## Tech stack

| Layer | Tools |
|---|---|
| **Backend** | Python 3.13, FastAPI, Pydantic, psycopg 3 |
| **Data** | PostgreSQL 16 with triggers, partial indexes and separate roles. Plain SQL migrations |
| **Integrations** | Salesforce REST API, ServiceNow Table API, OAuth 2.0 client credentials |
| **Frontend** | HTML, CSS and JS modules. No framework, no build step |
| **Infrastructure** | Docker Compose, Nginx, Azure (Bicep, VM, PostgreSQL Flexible Server, Key Vault, Monitor), Bash, PowerShell |
| **Testing and CI** | pytest, Playwright, ruff, mypy, GitHub Actions |
| **Reporting** | Power BI project files on top of read-only SQL views |

## Quick start

All you need is Docker and Python 3. No accounts or API keys.

```bash
git clone https://github.com/ah437/CivicLoop.git
cd CivicLoop
python3 scripts/make_env.py      # writes .env with random secrets
docker compose up --build
```

Then open **http://localhost:8080**. To get into the operations page, log in as `operator` with the `CONSOLE_PASSWORD` from your `.env`.

CI runs these exact steps on a clean machine on every push, so they should work first try. If you want to skip Docker, or set up Azure or Power BI, check out [Getting started](docs/getting-started.md).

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
| **Service, API, worker and UI** | Working. 147 tests run on every push, including one where 30% of calls fail |
| **Docker, backup and restore** | Working. CI does all of it from a clean machine every time |
| **Power BI report** | Working. Opened in Power BI Desktop and checked against the raw data |
| **Salesforce** | Client, Apex and metadata are done. Next step is connecting a real org |
| **ServiceNow** | Client is done, and both scripts are tested in Node. Next step is connecting a real instance |
| **Azure** | Live at [civicloop-4zjzla.northcentralus.cloudapp.azure.com](https://civicloop-4zjzla.northcentralus.cloudapp.azure.com). Deployed with one command and checked from outside |
| **User testing** | The [online test](docs/product/wording-test.md) is ready. Next step is getting real people to take it |

See the [full status](docs/status.md) for what's simulated and what isn't. I also wrote up [how this was built](docs/how-this-was-built.md), including where AI helped.

## About this project

CivicLoop is an independent portfolio project inspired by 311 Toronto. It's not affiliated with or endorsed by the City of Toronto. If you need to report a real problem, use [311 Toronto](https://www.toronto.ca/home/311-toronto-at-your-service/).

The code is [MIT](LICENSE). City data contains information licensed under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/) and the [Open Government Licence – Vancouver](https://opendata.vancouver.ca/pages/licence/).

CivicLoop's name, logo and design are its own. I [deliberately left out](docs/brand.md#why-theres-no-city-logo) the City's logo and 311 marks.
