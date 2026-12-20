# CivicLoop 311

[![CI](https://github.com/ah437/CivicLoop/actions/workflows/ci.yml/badge.svg)](https://github.com/ah437/CivicLoop/actions/workflows/ci.yml)

**When a 311 request closes, the resident should know what happened and why.** CivicLoop keeps one request in step between the system that takes the report (Salesforce) and the system that sends the crew (ServiceNow), and turns the result into a plain answer.

> Independent student project. Not affiliated with the City of Toronto. Every request is simulated, and Salesforce and ServiceNow are stand-ins that run with the project. The figures on the *Real outcomes* page are real public data.

![One request shown as three copies: what the resident reads, what the rules decided, and what the software sent](docs/images/demo-wrong-team.png)

## Why

Toronto's 2025 file of 311 requests has 500,269 rows. 51,669 of them are cancelled, and the file has no column for a reason. Vancouver publishes one. The City's own [June 2026 report](https://www.toronto.ca/legdocs/mmis/2026/cc/bgrd/backgroundfile-288660.pdf) says duplicate requests are often cancelled and customers then cannot see progress. It plans clearer outcomes for all requests by the end of 2027. This project shows one way the systems behind that could work.

## Try it

You need Docker and Python 3. Nothing else, and no accounts.

```bash
git clone https://github.com/ah437/CivicLoop.git && cd CivicLoop
python3 scripts/make_env.py          # writes .env with random secrets
docker compose up --build
```

Open <http://localhost:8080>. Tick a situation and send the report. For the operations page, sign in as `operator` with the `CONSOLE_PASSWORD` from `.env`. [Setup](docs/setup.md) covers running without Docker, Power BI, Azure and the real products.

## What it does

![Architecture: Salesforce to API to PostgreSQL to worker to ServiceNow, and back](web/assets/architecture.svg)

| When | What the service does |
|---|---|
| A crew finishes, or cannot | Closes the request only with a reason the resident can read |
| Two people report one problem | Joins the reports, sends one crew, and answers both people |
| The wrong team gets it | Moves it and keeps the same reference number |
| A message arrives twice, late or out of order | Keeps it in the history and changes nothing |
| A system is down | Waits, tries again, and after six tries asks a person |
| Two systems disagree | Finds it by comparing records every 15 minutes |

## Does it work?

Measured on GitHub's machines and repeated on every change. [Test results](docs/technical/testing.md) has the detail and the limits.

| Test | Result |
|---|---|
| 2,000 requests, messages repeated and shuffled, 30% of calls failing, three runs | 0 wrong, 0 extra work orders. A simple design got 419 to 452 wrong and made 365 to 403 extra orders |
| 120 reports a minute for 4 minutes (target: 20) | All 2,712 updates sent within 60 seconds. 95% within 0.24 seconds |
| Database deleted, then restored from a backup | Running again in 21 seconds with every request |
| Automated tests | 130, covering 24 of 24 [requirements](docs/business/traceability.md) |

**Not tested:** real Salesforce, real ServiceNow, a live Azure deployment, the report inside Power BI Desktop, and usability with real people. [Status](docs/status.md) says what each one needs.

## Where to look

| If you care about | Start with |
|---|---|
| **Systems analysis** | [Architecture](docs/technical/architecture.md), [API](docs/technical/api.md), [database](docs/technical/database.md), [Salesforce](docs/technical/integration-salesforce.md) and [ServiceNow](docs/technical/integration-servicenow.md) integration, [runbook](docs/technical/runbook.md), [incidents and defects](docs/technical/incidents.md), [security](docs/technical/security.md) |
| **Product** | [Strategy](docs/product/strategy.md), [stories](docs/product/user-stories.md), [roadmap](docs/product/roadmap.md), [wording test](docs/product/wording-test.md) |
| **Business analysis** | [Problem and processes](docs/business/problem-and-processes.md), [requirements](docs/business/requirements.md), [decision tables](docs/business/decision-tables.md), [functional specification](docs/business/functional-specification.md), [fit-gap](docs/business/fit-gap.md), [acceptance tests](docs/business/acceptance-tests.md) |
| **Reporting** | [Power BI report](docs/power-bi.md) |
| **Code** | [`service.py`](src/civicloop/service.py) applies messages, [`rules.py`](src/civicloop/rules.py) decides, [`outbox.py`](src/civicloop/outbox.py) sends, [`test_failure.py`](tests/test_failure.py) tries to break it |

![Real figures: 51,669 of 500,269 Toronto requests cancelled, with no reason given, and the reasons Vancouver publishes](docs/images/real-outcomes.png)

![The operations page with a stopped message, the reason, and buttons to send it again or skip it](web/assets/operations.png)

## Built with

Python, FastAPI, PostgreSQL, plain HTML and JavaScript, Docker, Nginx, Bicep, Power BI and GitHub Actions. [Decisions](docs/technical/decisions.md) explains each choice and what was left out. [How this was built](docs/how-this-was-built.md) explains the part an AI assistant played.

Code: [MIT](LICENSE). City data: Open Government Licences of [Toronto](https://open.toronto.ca/open-data-licence/) and [Vancouver](https://opendata.vancouver.ca/pages/licence/).
