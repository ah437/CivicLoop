# API

The running service has an interactive page at `/api-docs` and a machine-readable description at `/openapi.json`. This page explains the parts that matter to someone connecting a system.

## Sign in

OAuth 2.0 client credentials. Each application gets its own id, secret and scopes. Tokens last 30 minutes.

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

Create an application with `civicloop create-client <name> --scope <scope>`. The secret is shown once and saved only as a hash.

## Send an event

`POST /v1/events/cases` and `POST /v1/events/work-orders`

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

The answer says what happened:

```json
{ "result": "APPLIED", "detail": "The team closed the request without doing the work", "reference": "CL-2026-001001", "repeat": false }
```

`IGNORED` is also a success. The message was understood and kept, but it was late or changed nothing.

## Rules for senders

1. **Give each message its own `message_id`, and send the same one when you try again.** A repeat returns the first answer with `"repeat": true`.
2. **Count every change to a work order in `sequence`.** CivicLoop uses it to ignore messages that arrive late.
3. **Try again after no answer, 401, 404, 429 or 5xx.** Wait longer each time. A 404 can mean your event overtook ours.
4. **Do not try again after 422.** The data is wrong. Correct it, then send it with the same `message_id`.

## Errors

Errors follow RFC 9457 (`application/problem+json`). Rely on `code`. The text can change.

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

Every answer has an `X-Request-Id` header, and the same id is in the logs. Every request has one `trace_id`. It goes to ServiceNow in `u_trace_id` and to both systems in the `X-Trace-Id` header. Search for it on the operations page, or in the logs:

```bash
docker compose logs --no-log-prefix api worker | jq -c 'select(.trace_id == "3f9df6e4423b4986a29605f8b9aaa15c") | {time, event, result, detail}'
```

## Other addresses

| Path | For |
|---|---|
| `GET /healthz` | Is the process running? |
| `GET /readyz` | Does the database answer, and was a worker seen in the last minute? |
| `GET /v1/requests/{reference}` | One request, with the three views |
| `GET /v1/metrics/daily` | Delivery figures by day |
| `/public/v1/…` | The demonstration and real-data pages. No sign-in, rate limited |
| `/console/v1/…` | The operations page. Cookie sign-in |
