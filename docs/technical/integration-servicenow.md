# ServiceNow integration

**Status: written and checked against the simulator. Not yet tried in a real ServiceNow instance.**

| | |
|---|---|
| ServiceNow owns | The work order, the crew, the schedule |
| CivicLoop owns | Which team has the request, and the link to the resident's case |
| Out of CivicLoop | The worker creates and cancels work orders through the Table API |
| Into CivicLoop | A business rule writes an event row with each change. A scheduled job sends it |
| Sign-in | OAuth 2.0 client credentials in both directions |

## Table

`u_civicloop_work_order`, extending **Task**, so most fields exist already.

| Field | Direction | Notes |
|---|---|---|
| `correlation_id` | Out | Our key, such as `CL-2026-001001-1`. Give it a unique index |
| `correlation_display` | Out | `CivicLoop 311` |
| `short_description` | Out | Request type |
| `assignment_group` | Out | Sent by name, so `sysparm_input_display_value=true` is needed. Two groups: *CivicLoop Solid Waste* and *CivicLoop Water* |
| `u_reference`, `u_location`, `u_trace_id` | Out | For the crew and for tracing |
| `state` | Both | 1 Open, 2 Work in Progress, 3 Closed Complete, 4 Closed Incomplete. We set 4 when we cancel |
| `u_accepted` | In | Crew ticks it to accept |
| `u_outcome_code`, `u_note` | In | Required to close |
| `u_target_division`, `u_move_reason` | In | Filled in when the work belongs to another team |
| `sys_mod_count` | In | Counts changes. Sent as `sequence`, which is how late messages are spotted |

A second table, `u_civicloop_event`, holds events waiting to be sent: `u_body` (JSON), `u_state` (waiting, sent, stopped), `u_tries`, `u_last_status`.

## Two behaviours that shaped the design

**A lost reply can create a second order.** The worker looks for `correlation_id` before it creates anything. If an earlier try worked but its reply was lost, the order is already there.

**By default, ServiceNow ignores what it does not recognise.** It drops an unknown field when saving. It also ignores an unknown field in a search, and then returns *any* row. If someone renamed `correlation_id`, a simple client would attach our request to a stranger's order. So the client checks that the row it got back really has our key, and stops if it does not. [A drill](incidents.md#5-servicenow-renames-a-field) covers this.

## Calls

| Purpose | Call |
|---|---|
| Sign in | `POST /oauth_token.do` |
| Find an order | `GET /api/now/table/u_civicloop_work_order?sysparm_query=correlation_id=…` |
| Create an order | `POST /api/now/table/u_civicloop_work_order?sysparm_input_display_value=true` → 201 |
| Cancel an order | `PATCH /api/now/table/u_civicloop_work_order/{sys_id}` with `state` 4 |
| Compare records | `GET` with `correlation_idSTARTSWITHCL-^ORDERBYcorrelation_id`, 500 at a time |

## Connect a real instance

You need a free Personal Developer Instance. ServiceNow takes back an instance that nobody uses, so sign in often and export your work as an update set.

1. Create the two tables above, and the two groups.
2. Create a user `civicloop.integration` that can read, create and write these two tables and nothing else.
3. Create an OAuth client for CivicLoop with the client-credentials grant, tied to that user.
4. Add the business rule in [`queue-event.js`](../../integrations/servicenow/queue-event.js).
5. Create a REST message `CivicLoop` with a `POST` method `work_order_event` to `https://<your address>/v1/events/work-orders`. Use an OAuth profile with a client from `civicloop create-client servicenow --scope events:work`.
6. Add the scheduled script in [`send-events.js`](../../integrations/servicenow/send-events.js), every 30 seconds.
7. In `.env`, set `WORK_BASE_URL`, `WORK_CLIENT_ID` and `WORK_CLIENT_SECRET`. Restart the worker.
8. Create a request, then accept, start and close its order. Watch the operations page.

**Check these first, because the simulator cannot prove them:** the two scripts run, the integration user has no more access than it needs, and the client-credentials grant is switched on for your version.
