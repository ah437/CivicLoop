[Docs](../README.md) / [Architecture](README.md) / **API**

# API

There's an interactive version at `/api-docs` when the app is running, and an OpenAPI spec at `/openapi.json`. This page covers what you'd need to know before hooking another system up to it.

## Authentication

OAuth 2.0 client credentials. Every client gets its own ID, secret and scopes, and tokens last 30 minutes.

```bash
curl -s http://localhost:8080/oauth/token \
  -d grant_type=client_credentials -d client_id=work-simulator -d client_secret="$SIM_WORK_EVENT_SECRET"
```

| Scope | Allows |
|---|---|
| `events:crm` | Send case events |
| `events:work` | Send work-order events |
| `requests:read` | Read a request |
| `metrics:read` | Read daily figures |

Create a client with `civicloop create-client <name> --scope <scope>`. The secret is only printed once, and just a hash is stored.

## Sending events

`POST /v1/events/cases` for Salesforce, `POST /v1/events/work-orders` for ServiceNow.

```json
{
  "event": "order.cancelled",
  "message_id": "8c1f0e5b-3",
  "occurred_at": "2026-12-20T15:04:05Z",
  "correlation_id": "CL-2026-001001-1",
  "order_id": "8c1f0e5b",
  "sequence": 3,
  "outcome_code": "NOT_FOUND",
  "note": "The crew checked both sides of the street."
}
```

| Event | Also needs | Effect |
|---|---|---|
| `case.created` | `case_id`, `request_type`, `location_key` | Opens a request, or joins it to an earlier report |
| `case.withdrawn` | `case_id` | Closes the request, unless others depend on it |
| `order.accepted` | | Request is with a team |
| `order.started` | | Request is in progress |
| `order.completed` | `outcome_code` | Closes the request: work done |
| `order.cancelled` | `outcome_code`, sometimes `note` | Closes the request: work not done |
| `order.wrong_division` | `target_division`, `reason` | Moves the request, same reference number |

The response tells you what happened:

```json
{ "result": "APPLIED", "detail": "The team closed the request without doing the work", "reference": "CL-2026-001001", "repeat": false }
```

`IGNORED` isn't an error. It just means the event was understood and stored, but it was either late or didn't change anything.

## Rules for senders

1. **Give every event a unique `message_id`, and reuse it when you retry.** A repeat gets the original answer back with `"repeat": true`.
2. **Increment `sequence` on every change to a work order.** That's how late events get caught.
3. **Retry on timeouts, 401, 404, 429 and 5xx, with backoff.** A 404 might just mean your event got here before ours did.
4. **Don't retry a 422.** It means the data is wrong. Fix it, then resend with the same `message_id`.

## Errors

Errors use `application/problem+json` (RFC 9457). Match on `code`, not the text, since the text might change.

```json
{
  "type": "urn:civicloop:problem:outcome_required", "status": 422, "code": "outcome_required",
  "title": "The update breaks a business rule",
  "detail": "A cancelled work order needs a reason from the approved list",
  "rule": "BR-04", "field": "outcome_code"
}
```

| Status | Codes |
|---|---|
| 401 | `token_invalid`, `client_invalid`, `not_signed_in`, `sign_in_refused` |
| 403 | `scope_missing`, `role_missing`, `csrf` |
| 404 | `case_not_found`, `order_not_found`, `request_not_found` |
| 409 | `case_exists`, `no_review_needed`, `not_parked` |
| 413, 429 | `too_large`, `too_many` (see `Retry-After`) |
| 422 | `invalid_message` (lists the fields), `outcome_required`, `outcome_not_allowed`, `unknown_outcome`, `note_required`, `target_required`, `same_division`, `reason_required`, `unknown_division`, `unknown_request_type`, `others_depend` |
| 503 | `database_unavailable`, `worker_missing`, `simulator_unavailable` |

## Tracing

Every response carries an `X-Request-Id`, which also shows up in the logs. Each 311 request gets one `trace_id` that travels with it to both systems: `u_trace_id` in ServiceNow, and the `X-Trace-Id` header everywhere. Paste it into the search box on the operations page, or grep the logs:

```bash
docker compose logs --no-log-prefix api worker | jq -c 'select(.trace_id == "3f9df6e4423b4986a29605f8b9aaa15c") | {time, event, result, detail}'
```

## Other endpoints

| Path | What it's for |
|---|---|
| `GET /healthz` | Is the process up? |
| `GET /readyz` | Is the DB answering, and has a worker checked in during the last minute? |
| `GET /v1/requests/{reference}` | One request, with all three views |
| `GET /v1/metrics/daily` | Delivery numbers per day |
| `/public/v1/…` | The demo and real-data pages. No auth, rate limited |
| `/console/v1/…` | The operations console. Cookie auth |

---

Previous: [Database](database.md) &nbsp;|&nbsp; Next: [Technical decisions](decisions.md)
