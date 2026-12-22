[Docs](../README.md) / **Architecture**

<img src="../images/section-architecture.svg" alt="Architecture" width="100%">

CivicLoop sits in the middle of two systems that don't know about each other. Salesforce handles everything to do with the resident, and ServiceNow handles the crew's work. CivicLoop takes care of what's in between: the reference number, the business rules and the history.

<img src="../../web/assets/architecture.svg" alt="Architecture diagram" width="100%">

| Component | What it does | Code |
|---|---|---|
| **API** | Checks who's calling, validates the event, applies the rules and saves everything in one transaction | [`api/`](../../src/civicloop/api), [`service.py`](../../src/civicloop/service.py) |
| **Worker** | Works through the outbox in order, retries failures, runs health checks and compares records | [`worker.py`](../../src/civicloop/worker.py), [`outbox.py`](../../src/civicloop/outbox.py), [`reconcile.py`](../../src/civicloop/reconcile.py) |
| **PostgreSQL** | Requests, history, inbox and outbox. It also enforces the rules that should never be broken | [`db/migrations`](../../db/migrations) |
| **Web UI** | The demo, the real-data page and the operations console | [`web/`](../../web) |
| **Simulators** | Fake Salesforce and ServiceNow, but over real HTTP | [`src/simulators`](../../src/simulators) |
| **Nginx** | The only thing with a public port. Handles TLS, size limits and rate limits | [`infra/nginx`](../../infra/nginx) |

The API and the worker are the same codebase, just started with two different commands. They share a DB but can be scaled separately.

## Why an inbox and an outbox

The obvious way to do this is: an event comes in, you update the DB, then you call ServiceNow. But if the process crashes between those two steps, the DB has the change and ServiceNow never hears about it. Doing it the other way around just gives you the opposite problem.

The outbox fixes that. "Tell ServiceNow" is saved as a row in the same DB, in the same transaction as the change itself. The worker picks it up afterwards and keeps trying until it goes through.

The inbox does the same thing for incoming events. Every event ID gets recorded, so if a sender retries (which happens a lot), the second copy just gets the original answer back and nothing is applied twice.

## Following one request

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "Segoe UI, Arial, sans-serif", "primaryColor": "#ffffff", "primaryBorderColor": "#1d2758", "primaryTextColor": "#1d2758", "lineColor": "#56608a", "secondaryColor": "#fff1b3", "tertiaryColor": "#f4f6fb", "clusterBkg": "#f4f6fb", "clusterBorder": "#c9d0e6", "edgeLabelBackground": "#ffffff", "actorBkg": "#ffffff", "actorBorder": "#1d2758", "signalColor": "#1d2758", "noteBkgColor": "#fff1b3", "noteBorderColor": "#e2c65a", "activationBkgColor": "#e6eaf6"}}}%%
sequenceDiagram
    participant S as Salesforce
    participant A as API
    participant D as PostgreSQL
    participant W as Worker
    participant N as ServiceNow
    S->>A: case.created (message number, case, place)
    A->>D: one transaction: inbox + request + history + outbox
    A-->>S: 200, reference CL-2026-001001
    W->>D: take the oldest message that is due
    W->>N: is there already an order with our key?
    N-->>W: no
    W->>N: create the order
    N-->>W: 201
    W->>D: mark as sent, request is now with a team
    W->>S: update the case
    N->>A: order.completed (sequence 3, outcome WORK_DONE)
    A->>D: one transaction: inbox + request + history + outbox
    W->>S: close the case with the outcome
```

## When things go wrong

<img src="../images/outage.svg" alt="Three failed tries while ServiceNow is down, then one that works" width="100%">

| Failure | What happens |
|---|---|
| The sender never got our reply, so it sends the event again | The inbox already has that ID, so it gets the first answer back |
| Events arrive out of order | Each work order numbers its changes. Anything older than the last one applied goes into the history but isn't applied |
| ServiceNow creates the order but its reply is lost | The next try searches for our key first, finds the order and moves on |
| The other system is down, slow or rate-limiting us | Retries after about 2, 4, 8, 16 and 32 seconds, with some jitter. After six tries the message is parked for an operator |
| Our secret is wrong, or someone renamed a field | Parks right away, since retrying won't fix it |
| The worker dies mid-delivery | Its row lock gets released, another worker picks up the message, and resending it is safe |
| Both systems look healthy but disagree | Reconciliation catches it within 15 minutes |

A parked message only holds back later messages **for the same case or work order**. Everything else keeps flowing. If the newer status went out first and the older one got replayed later, it would overwrite the newer one.

Here's what an outage looks like in the app. The first three tries fail and the fourth gets through:

<img src="../images/copies-system-down.png" alt="The three copies of a request that ran into an outage" width="100%">

## Known limits

- **One region, one server, one DB.** If the server dies, you restore from backup. There's no failover. Fine for a demo, not for an actual city.
- **The worker holds a DB connection open while it waits on HTTP.** With three senders that's only three connections, so it's not a problem yet. At around 50 senders it would be, and leases would fix it.
- **Rate limits are kept in memory**, so two API instances would each allow the full rate. Nginx also limits per IP address.
- **Demo requests never get deleted.** History is append-only, so a busy public instance would need a retention policy.

---

Previous: [Project status](../status.md) &nbsp;|&nbsp; Next: [Database](database.md)
