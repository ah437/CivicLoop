[Docs](../README.md) / **Architecture**

<img src="../images/section-architecture.svg" alt="Architecture" width="100%">

CivicLoop sits between two systems that don't know about each other. Salesforce owns the conversation with the resident. ServiceNow owns the crew's work. CivicLoop owns the bits in between: the reference number, the rules and the history.

<img src="../../web/assets/architecture.svg" alt="Architecture diagram" width="100%">

| Component | What it does | Code |
|---|---|---|
| **API** | Authenticates the caller, validates the event, applies the rules and saves everything in one transaction | [`api/`](../../src/civicloop/api), [`service.py`](../../src/civicloop/service.py) |
| **Worker** | Drains the outbox in order, retries, runs health checks and compares records | [`worker.py`](../../src/civicloop/worker.py), [`outbox.py`](../../src/civicloop/outbox.py), [`reconcile.py`](../../src/civicloop/reconcile.py) |
| **PostgreSQL** | Requests, history, inbox and outbox. Also enforces the rules that must never break | [`db/migrations`](../../db/migrations) |
| **Web UI** | The demo, the real-data page and the operations console | [`web/`](../../web) |
| **Simulators** | Stand in for Salesforce and ServiceNow over real HTTP | [`src/simulators`](../../src/simulators) |
| **Nginx** | The only thing with a public port. TLS, size limits, rate limits | [`infra/nginx`](../../infra/nginx) |

The API and the worker are the same codebase started with two different commands. They share a DB but scale separately.

## Why an inbox and an outbox

Picture the obvious version: an event comes in, you update the DB, then you call ServiceNow. If the process dies between those two steps, the DB says one thing and ServiceNow never heard about it. Flip the order and you get the opposite problem.

The outbox gets rid of that gap. "Tell ServiceNow" becomes a row in the same DB, written in the same transaction as the change itself. The worker picks it up afterwards and keeps trying until it's delivered.

The inbox does the same job in the other direction. Every event ID is recorded, so when a sender retries (and they do), the second copy gets the original answer back and nothing is applied twice.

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
| The sender never got our reply, so it sends the event again | The inbox already has that ID. It gets the first answer back |
| Events arrive out of order | Each work order counts its changes. Anything older than the last one applied is kept in the history but not applied |
| ServiceNow creates the order but its reply is lost | The next try searches for our key first, finds the order and moves on |
| The other system is down, slow or rate-limiting us | Waits of about 2, 4, 8, 16 and 32 seconds, with some jitter. After six tries the message parks for an operator |
| Our secret is wrong, or someone renamed a field | Parks straight away. Waiting won't fix it |
| The worker dies mid-delivery | Its row lock is released, another worker picks the message up, and sending it again is safe |
| Both systems look healthy but disagree | Reconciliation catches it within 15 minutes |

A parked message holds back later ones **for the same case or work order**, and nothing else. Sending the newer status first and replaying the older one later would undo the newer one.

This is what an outage looks like in the app. Three tries fail, the fourth gets through:

<img src="../images/copies-system-down.png" alt="The three copies of a request that ran into an outage" width="100%">

## Known limits

- **One region, one server, one DB.** Losing the server means a restore, not a failover. That's fine for a demo and wrong for a city.
- **The worker keeps a DB connection open while it waits on HTTP.** With three senders that's three connections, so it doesn't matter yet. Around 50 senders it would, and leases would be the fix.
- **Rate limits live in memory**, so two API instances would each allow the full rate. Nginx limits per address as well.
- **Demo requests are never deleted.** History is append-only, so a busy public instance would need a retention policy.

---

Previous: [Project status](../status.md) &nbsp;|&nbsp; Next: [Database](database.md)
