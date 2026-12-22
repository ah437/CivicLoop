[Docs](../README.md) / [Architecture](README.md) / **Database**

# Database

PostgreSQL 16, built from the numbered SQL files in [`db/migrations`](../../db/migrations). No ORM. Once a migration has run you can't edit it, because the runner checks its hash and stops if anything changed.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "Segoe UI, Arial, sans-serif", "primaryColor": "#ffffff", "primaryBorderColor": "#1d2758", "primaryTextColor": "#1d2758", "lineColor": "#56608a", "secondaryColor": "#fff1b3", "tertiaryColor": "#f4f6fb", "clusterBkg": "#f4f6fb", "clusterBorder": "#c9d0e6", "edgeLabelBackground": "#ffffff", "actorBkg": "#ffffff", "actorBorder": "#1d2758", "signalColor": "#1d2758", "noteBkgColor": "#fff1b3", "noteBorderColor": "#e2c65a", "activationBkgColor": "#e6eaf6"}}}%%
erDiagram
    REQUEST ||--o{ WORK_ORDER : "has, one open at a time"
    REQUEST ||--o{ EVENT : "history"
    REQUEST ||--o{ INBOX : "messages in"
    REQUEST ||--o{ OUTBOX : "messages out"
    OUTBOX ||--o{ DELIVERY_ATTEMPT : "every try"
    REQUEST |o--o{ REQUEST : "linked reports"
    OUTCOME |o--o{ REQUEST : "closes with"
    DIVISION ||--o{ WORK_ORDER : "does"
    REQUEST {
        uuid id PK
        text reference UK "CL-2026-001001"
        text status FK
        text outcome_code FK
        uuid duplicate_of FK
        text crm_case_id UK
        text trace_id
        boolean needs_review
    }
    WORK_ORDER {
        bigint id PK
        uuid request_id FK
        int order_no "1, 2, 3"
        text correlation_id UK "our key in ServiceNow"
        text external_id "their key"
        int last_sequence "newest change applied"
        text status "OPEN, REPLACED, DONE"
    }
    EVENT {
        bigint id PK
        text kind
        boolean applied "false: kept, not applied"
        text detail
    }
    INBOX {
        text source PK
        text message_id PK
        text result "APPLIED, IGNORED, REJECTED"
        int repeats
    }
    OUTBOX {
        bigint id PK
        text target "CRM, WORK"
        text stream_key "sent in order within a stream"
        text state "PENDING, SENT, PARKED, SKIPPED"
        int attempts
    }
```

Each schema has one job, and the service's DB login can only do what it actually needs to:

| Schema | What's in it | Who can write |
|---|---|---|
| `ref` | Outcomes, teams, allowed status changes, settings | Migrations only |
| `core` | Requests, work orders, history | The service. It can't delete anything, and history is append-only |
| `msg` | Inbox, outbox, delivery attempts, reconciliation runs | The service |
| `sec` | API clients, operators, audit log | CLI commands. The service can only record sign-ins |
| `ops` | Health checks, heartbeats, incidents | The service and CLI |
| `product`, `lab`, `opendata` | Page counts, test answers, rule comparison, city counts | The service and CLI |
| `report` | Views for Power BI | Nobody. The report login can read this schema and nothing else |

## Rules the DB enforces itself

These hold even if there's a bug in the Python or someone runs SQL by hand:

- A closed request has an outcome and a closing time. An open one has neither.
- Status changes have to be listed in `ref.status_transition`.
- A closed request never changes. Neither do reference numbers or case IDs.
- Only one work order can be open per request.
- "Another reason" needs a note.
- History and the audit log can't be updated or deleted.

[`test_requests.py`](../../tests/test_requests.py) tries to break each one of these directly in SQL.

## Handy queries

Everything that happened to one request:

```sql
SELECT step_no, at, source, step, result, detail
FROM report.fact_step WHERE reference = 'CL-2026-001001' ORDER BY step_no;
```

Delivery per day, including p95:

```sql
SELECT date, messages, within_target, p95_seconds, failed_attempts
FROM report.daily_service WHERE messages > 0 ORDER BY date;
```

Parked messages, and how many are stuck behind each one:

```sql
SELECT o.id, r.reference, o.target, o.last_error,
       count(w.id) AS waiting_behind
FROM msg.outbox o
JOIN core.request r ON r.id = o.request_id
LEFT JOIN msg.outbox w ON w.stream_key = o.stream_key AND w.id > o.id AND w.state = 'PENDING'
WHERE o.state = 'PARKED'
GROUP BY o.id, r.reference ORDER BY o.id;
```

## Tuning the hottest query

The worker asks "what's due next?" about 12 times a second, so that query has to be fast. I measured it with 220,000 messages in the table, 20,000 of them waiting:

| Version | Time | Reads |
|---|---|---|
| No indexes | 18 to 25 ms | 7,172 pages |
| Partial index, compared with `clock_timestamp()` | 2.6 ms | All 20,000 waiting rows |
| Partial index, compared with `now()` | **0.02 to 0.03 ms** | **2 pages** |

That last improvement was a one-word change. `clock_timestamp()` can return a different value for each row, so Postgres can't use it to pick a starting point in the index. `now()` stays the same for the whole transaction, so it can.

I found this during [a drill](../operations/incidents.md#practice-an-index-disappears) where I dropped the indexes on purpose. The partial indexes only cover waiting messages, so they stay small even as the table grows.

---

Previous: [Architecture](README.md) &nbsp;|&nbsp; Next: [API](api.md)
