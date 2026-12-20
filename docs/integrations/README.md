[Docs](../README.md) / **Integrations**

<img src="../images/section-integrations.svg" alt="Integrations" width="100%">

Two enterprise systems, two very different APIs, and one set of guarantees on top.

| | Salesforce | ServiceNow |
|---|---|---|
| **Holds** | The resident's case | The crew's work order |
| **Sends us** | `case.created`, `case.withdrawn` | `order.accepted`, `order.started`, `order.completed`, `order.cancelled`, `order.wrong_division` |
| **We call** | REST API, `PATCH` on the Case | Table API, on a custom table |
| **How it sends events** | Apex trigger and a queueable job | Business rule and a scheduled job |
| **Auth** | OAuth 2.0 client credentials, both ways | OAuth 2.0 client credentials, both ways |
| **Watch out for** | Doesn't say when a token expires | Silently ignores fields it doesn't know |
| **Details** | [Salesforce](salesforce.md) | [ServiceNow](servicenow.md) |

## What both clients share

Everything common lives in [`clients/base.py`](../../src/civicloop/clients/base.py): token handling, timeouts, and the decision that matters most, which is whether a failure is worth retrying.

| Answer | Retry? | Why |
|---|---|---|
| Timeout, connection error, 5xx | Yes | Might work in a minute |
| 429 | Yes, after `Retry-After` | They asked us to slow down |
| 401 | Once, with a fresh token | Tokens expire. A second 401 means something's actually wrong |
| Any other 4xx | No | The data or the config is wrong, so a person has to look |

## No accounts? No problem

By default CivicLoop talks to [simulators](simulators.md) that run alongside it. The client code is exactly the same, and only the base URL changes. So you can clone the repo and see everything work, including the failures.

> [!IMPORTANT]
> The real Salesforce and ServiceNow setup is written but hasn't been tried against live accounts yet. Each page lists what to check first.

---

Previous: [Testing](../architecture/testing.md) &nbsp;|&nbsp; Next: [Salesforce](salesforce.md)
