[Docs](README.md) / **Project status**

# Project status

What works, what's actually been tested, and what still needs an account, a machine or a real person.

## Proven

| What | How |
|---|---|
| The service, rules, API, worker and simulators | 147 automated tests on every push |
| Starting from a fresh clone with Docker | CI does it on a clean machine, every push |
| Backup and restore | Same |
| The website, both live and offline | Tested in a real browser |
| Azure | Running at [civicloop-4zjzla.northcentralus.cloudapp.azure.com](https://civicloop-4zjzla.northcentralus.cloudapp.azure.com) since 20 December 2026. Checked from outside: HTTPS, demo, ports, private DB. A drill, a backup restore and the access review ran there. [How](getting-started.md#azure) |
| The Power BI report | Opened in Power BI Desktop. Every expected number matched, filters and drill-through work. [Details](operations/power-bi.md#whats-been-checked) |
| The Toronto and Vancouver numbers | The loader checks hashes and totals. A fresh download from the City on 20 December 2026 gave identical Toronto counts |

## Written, but not proven

| What | Checked so far | What it needs |
|---|---|---|
| Salesforce | Client works against the simulator. The metadata is valid XML, but the Apex hasn't been compiled | A free Developer Edition org and about a day. [Steps](integrations/salesforce.md#connect-a-real-org) |
| ServiceNow | Client works against the simulator. Both scripts run in Node on stand-ins for ServiceNow's objects, and the API accepts what they send | A free developer instance and about a day. [Steps](integrations/servicenow.md#connect-a-real-instance) |
| Public demo site | The offline copy works in a browser test | One GitHub setting. [Steps](getting-started.md#the-demo-on-github-pages) |

## Not started

| What | Why it matters |
|---|---|
| Testing the wording with real people | The whole point is that people *understand* the answer, and nobody's checked that yet. [The online test is built](product/wording-test.md), it just needs people. A [review](product/wording-review.md) already fixed four messages |
| Interviews with residents or 311 staff | The process maps are based on public documents only |
| Acceptance tests with someone playing the business | They pass as automated tests, but nobody else has reviewed them |

## What's real, what's simulated

| | |
|---|---|
| **Real** | The software, the test results, and the city statistics |
| **Simulated** | Every request, crew and resident, plus Salesforce and ServiceNow |
| **Made up for layout, and marked `SAMPLE`** | Usability answers in the Power BI report |
| **Proposed** | The business rules, outcomes and wording. They aren't City policy |

---

Previous: [Getting started](getting-started.md) &nbsp;|&nbsp; Next: [Architecture](architecture/README.md)
