# Architecture

CivicLoop sits between two systems that do not know each other. It owns the reference number, the rules and the history. Each outside system stays in charge of its own users.

![Architecture](../../web/assets/architecture.svg)

## Parts

| Part | Job | Where |
|---|---|---|
| API | Checks who is calling, checks the message, applies the rules, saves everything in one transaction | [`src/civicloop/api`](../../src/civicloop/api), [`service.py`](../../src/civicloop/service.py) |
| Worker | Sends queued messages in order, tries again, checks health, compares systems | [`worker.py`](../../src/civicloop/worker.py), [`outbox.py`](../../src/civicloop/outbox.py), [`reconcile.py`](../../src/civicloop/reconcile.py) |
| PostgreSQL | Holds requests, history, the inbox and the outbox, and enforces the rules that must never break | [`db/migrations`](../../db/migrations) |
| Website | The demonstration, the real-data page and the operations page | [`web`](../../web) |
| Simulators | Stand in for Salesforce and ServiceNow | [`src/simulators`](../../src/simulators) |
| Nginx | The only part with a public port. Encryption, size limits and rate limits | [`infra/nginx`](../../infra/nginx) |

The API and the worker are one program with two commands. They share code and a database, and can be scaled separately.

## One request, start to finish

```mermaid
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

## When something fails

| What goes wrong | What happens |
|---|---|
| The sender gets no reply and sends the message again | The inbox already has the message number. The sender gets the first answer again |
| Messages arrive in the wrong order | Each work order counts its changes. A message with an older count is kept, not applied |
| ServiceNow creates an order but its reply is lost | The next try looks for our key first and finds the order |
| A system is down, slow or busy | The worker waits 2, 4, 8, 16 and 32 seconds, give or take a quarter. After six tries the message stops and shows on the operations page |
| Our secret is wrong, or a field was renamed | The message stops at once. Waiting will not fix it |
| The worker dies while sending | Its database lock ends, and another worker sends the message again. Every call is safe to repeat |
| Both systems look fine but disagree | The comparison every 15 minutes finds it |

Here ServiceNow was down when the order was created. The pink copy shows three failed tries and the one that worked:

![A request during an outage, with three failed tries before the order was created](../images/demo-system-down.png)

A stopped message holds back later messages **about the same case or order only**. Sending a newer status first and an older one later would undo the newer one.

## Limits

- **One region, one server, one database.** A lost server means a restore, not a switch-over. That is enough for a demonstration.
- **The worker holds a database connection while it waits for another system.** With three senders that is three connections. Past roughly 50 senders, change it to take a lease and let go of the connection.
- **Rate limits are kept in memory.** Two copies of the API would each allow the full rate. Nginx also limits each address.
- **Demonstration requests are never deleted.** History is append-only, so a busy public site would need a clean-up policy.
