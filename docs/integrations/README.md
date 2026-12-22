[Docs](../README.md) / **Integrations**

<img src="../images/section-integrations.svg" alt="Integrations" width="100%">

CivicLoop connects to two enterprise systems with pretty different APIs, and gives the same guarantees for both.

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

Shared code lives in [`clients/base.py`](../../src/civicloop/clients/base.py): token handling, timeouts, and the most important part, deciding whether a failure is worth retrying.

| Answer | Retry? | Why |
|---|---|---|
| Timeout, connection error, 5xx | Yes | Might work in a minute |
| 429 | Yes, after `Retry-After` | They asked us to slow down |
| 401 | Once, with a fresh token | Tokens expire. A second 401 means something's actually broken |
| Any other 4xx | No | The data or config is wrong, so someone needs to look at it |

## No accounts? No problem

By default CivicLoop talks to [simulators](simulators.md) that run next to it. The client code is exactly the same, only the base URL is different. That way you can clone the repo and see everything working, failures included.

> [!IMPORTANT]
> The setup for the real Salesforce and ServiceNow is written, but I haven't tried it against live accounts yet. Each page lists what to check first.

---

Previous: [Testing](../architecture/testing.md) &nbsp;|&nbsp; Next: [Salesforce](salesforce.md)
