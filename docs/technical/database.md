# Database

PostgreSQL 16. Every table, rule and view comes from the numbered files in [`db/migrations`](../../db/migrations). A migration that has run cannot be edited: the runner compares fingerprints and stops.

```mermaid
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

| Schema | Holds | Who can change it |
|---|---|---|
| `ref` | Outcomes, teams, allowed status changes, settings | Migrations only |
| `core` | Requests, work orders, history | The service. Nobody can delete, and history cannot be changed |
| `msg` | Inbox, outbox, attempts, comparisons | The service |
| `sec` | Applications, people, audit log | Commands. The service can only record sign-ins |
| `ops` | Health checks, heartbeats, incidents | The service and commands |
| `product`, `lab`, `opendata` | Page counts, test answers, process comparison, city counts | The service and commands |
| `report` | Views for Power BI | Nobody. The report login can read this and nothing else |

## Rules the database enforces itself

- A closed request has an outcome and a closing time, and an open one has neither.
- A status change must be in `ref.status_transition`.
- A closed request, a reference number and a case number never change.
- A request has one open work order at most.
- "Another reason" needs a note.
- History and the audit log cannot be changed or deleted.

[`test_requests.py`](../../tests/test_requests.py) tries to break these directly in SQL.

## Queries worth reading

Everything about one request, in order:

```sql
SELECT step_no, at, source, step, result, detail
FROM report.fact_step WHERE reference = 'CL-2026-001001' ORDER BY step_no;
```

Delivery by day, with how long the slowest 5% took:

```sql
SELECT date, messages, within_target, p95_seconds, failed_attempts
FROM report.daily_service WHERE messages > 0 ORDER BY date;
```

Messages that stopped, and how many wait behind each:

```sql
SELECT o.id, r.reference, o.target, o.last_error,
       count(w.id) AS waiting_behind
FROM msg.outbox o
JOIN core.request r ON r.id = o.request_id
LEFT JOIN msg.outbox w ON w.stream_key = o.stream_key AND w.id > o.id AND w.state = 'PENDING'
WHERE o.state = 'PARKED'
GROUP BY o.id, r.reference ORDER BY o.id;
```

## Making the busiest query fast

The worker runs one query about 12 times a second: "which message is due next?" Measured with 220,000 messages, 20,000 of them waiting:

| Version | Time | Pages read |
|---|---|---|
| No indexes | 18 to 25 ms | 7,172 |
| Partial index, comparing with `clock_timestamp()` | 2.6 ms | reads all 20,000 waiting rows |
| Partial index, comparing with `now()` | 0.02 to 0.03 ms | 2 |

`clock_timestamp()` can change while the query runs, so PostgreSQL will not use it to choose where to start in the index. `now()` is fixed for the transaction, so it can. Found during [a drill](incidents.md#practice-an-index-disappears) that removed the indexes on purpose.

Partial indexes cover only waiting messages, so they stay small while the table grows.
