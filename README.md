# CivicLoop

A project based on Toronto 311, the City's line for anything that isn't an emergency, like potholes, noise or missed garbage pickup.

CivicLoop keeps a 311 request in sync between Salesforce, where the report comes in, and ServiceNow, where the crew gets the work order. When the request closes, the resident finds out why.

[Live demo](https://civicloop-4zjzla.northcentralus.cloudapp.azure.com) | [Docs](docs/README.md) | [Project status](docs/status.md)

![A report goes to the wrong team, gets moved, and closes with the same reference number](docs/images/demo.gif)

It runs against simulated versions of Salesforce and ServiceNow, with made-up requests. The city statistics are real.

## Why

When you report something to Toronto 311, you get a reference number and they send it to the right City team. But if you report a missed garbage bin, the public record might just say "Cancelled". You can't tell if a crew showed up, if it was a duplicate, or if you should report it again.

Toronto's 2025 open data has 500,269 requests, and 51,669 of them were cancelled with no reason given. The City [plans clearer outcomes](https://www.toronto.ca/legdocs/mmis/2026/cc/bgrd/backgroundfile-288660.pdf) by the end of 2027. This is my attempt at working out what the systems behind 311 would need to support that.

## How it works

![Salesforce, the CivicLoop API, PostgreSQL, the worker, ServiceNow, the web UI, Power BI and the simulators](web/assets/architecture.svg)

Sending a message between two systems is easy. The hard part is a reply that never comes back, the same message showing up twice, or updates arriving out of order.

- Inbox and outbox tables in PostgreSQL. The incoming event, what it changes and the messages to send are saved in [one transaction](src/civicloop/service.py), so it all happens or none of it does.
- A separate [worker](src/civicloop/outbox.py) sends the outgoing messages in order and retries with backoff. After six failed tries it stops and flags an operator.
- Messages have IDs and work-order updates have sequence numbers, so repeats and late arrivals get ignored.

The main rules:

- A request can't close without a reason, and the resident gets that reason plus a next step.
- Two reports of the same problem get linked. One crew goes, both people get an answer.
- If it goes to the wrong team, a new work order opens but the reference number stays the same.

The rest are in the [decision tables](docs/business/decision-tables.md).

## Run it

You need Docker and Python 3. No accounts or API keys.

```bash
git clone https://github.com/ah437/CivicLoop.git
cd CivicLoop
python3 scripts/make_env.py      # writes .env with random secrets
docker compose up --build
```

Open http://localhost:8080. For the operations page, log in as `operator` with the `CONSOLE_PASSWORD` from `.env`.

Running it without Docker, or on Azure, is covered in [getting started](docs/getting-started.md).

## Testing

147 tests run on every push. The [main one](tests/test_failure.py) sends 2,000 requests through the service while messages repeat, arrive out of order, and 30% of outgoing calls fail. Half of those failures happen after the other system already saved the change.

Requests left in the wrong state, over three runs:

| Design | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|
| Apply it and retry | 419 | 438 | 452 |
| CivicLoop | 0 | 0 | 0 |

[Testing](docs/architecture/testing.md) covers how these were run and what they don't prove.

## Limits

- It hasn't been connected to a real Salesforce org or ServiceNow instance. The clients are written and tested against the simulators, but the Apex hasn't been compiled.
- Nobody outside the project has tested whether the messages to residents make sense. The [test](docs/product/wording-test.md) is built and needs people.
- The business rules and wording are my proposals, not City policy.

## Stack

Python 3.13, FastAPI, PostgreSQL 16, plain HTML/CSS/JS, Docker Compose, Nginx, Azure (Bicep), Power BI, pytest and Playwright.

## Layout

```
src/civicloop/    API, business rules, worker, integrations
src/simulators/   fake Salesforce and ServiceNow that can fail on demand
db/migrations/    tables, triggers, roles and reporting views
web/              the UI
tests/            all 147 tests
integrations/     config for real Salesforce and ServiceNow accounts
powerbi/          report and data model
infra/            Nginx and Azure
scripts/          setup, backup, load test and failure drills
docs/             everything else
```

## Credits

Independent student project, not affiliated with the City of Toronto. To report a real problem, use [311 Toronto](https://www.toronto.ca/home/311-toronto-at-your-service/). [How this was built](docs/how-this-was-built.md) covers where AI helped.

Code is [MIT](LICENSE). Contains information licensed under the [Open Government Licence – Toronto](https://open.toronto.ca/open-data-licence/) and the [Open Government Licence – Vancouver](https://opendata.vancouver.ca/pages/licence/).
