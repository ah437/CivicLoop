<img src="images/section-docs.svg" alt="CivicLoop documentation" width="100%">

If you're new, start with [Architecture](architecture/README.md) and then [Incidents and drills](operations/incidents.md). Those two cover most of the design.

Otherwise, the docs follow the folder structure. If you open a folder on GitHub, its landing page shows up automatically.

### Start
- **[Getting started](getting-started.md)**: run it with or without Docker, put it online, or deploy it
- **[Project status](status.md)**: what's proven, what isn't, and what each gap needs

### [Architecture](architecture/README.md)
- **[Overview](architecture/README.md)**: components, the inbox and outbox, and what happens when things fail
- **[Database](architecture/database.md)**: schema, constraints, useful queries and a tuning story
- **[API](architecture/api.md)**: auth, events, errors and tracing
- **[Technical decisions](architecture/decisions.md)**: what was chosen, what it costs, and what was left out
- **[Testing](architecture/testing.md)**: the failure test, load results and how to run everything

### [Integrations](integrations/README.md)
- **[Salesforce](integrations/salesforce.md)**: field mapping, API calls, errors and org setup
- **[ServiceNow](integrations/servicenow.md)**: the custom table, two gotchas and instance setup
- **[Simulators](integrations/simulators.md)**: what they copy, and how to break them on purpose

### [Operations](operations/README.md)
- **[Runbook](operations/README.md)**: what to do when something's stuck, slow or down
- **[Incidents and drills](operations/incidents.md)**: what broke, how it was found and what changed
- **[Security](operations/security.md)**: threats, access, and known gaps
- **[Power BI report](operations/power-bi.md)**: the pages, the data model and how to open it

### [Product](product/README.md)
- **[Strategy](product/README.md)**: the user, the question, the alternatives and the metrics
- **[User stories](product/user-stories.md)**: six stories with acceptance criteria
- **[Roadmap](product/roadmap.md)**: RICE scores, releases, and what got stopped
- **[Wording test](product/wording-test.md)**: the online test, and the script for live sessions
- **[Wording review](product/wording-review.md)**: what was wrong before anyone tested it

### [Business analysis](business/README.md)
- **[Problem and processes](business/README.md)**: evidence, today's process and the proposed one
- **[Requirements](business/requirements.md)**: 24 of them, each with a test
- **[Decision tables](business/decision-tables.md)**: every business rule, readable without code
- **[Functional specification](business/functional-specification.md)**: behaviour and status mapping
- **[Fit-gap](business/fit-gap.md)**: what Salesforce and ServiceNow can already do, and three options
- **[Acceptance tests](business/acceptance-tests.md)**: 20 scripts to run by hand
- **[Change request](business/change-request-01.md)**: a worked impact assessment
- **[Traceability](business/traceability.md)**: requirement to test, generated from the code

### About
- **[How this was built](how-this-was-built.md)**: including the AI assistance
- **[Brand](brand.md)**: the logo, the colours, and why the City's logo isn't here
