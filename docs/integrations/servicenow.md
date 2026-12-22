[Docs](../README.md) / [Integrations](README.md) / **ServiceNow**

# ServiceNow

> [!IMPORTANT]
> Not connected to a real instance yet. The client is tested against the simulator, and [both scripts are run in Node](../../tests/test_servicenow_scripts.py) on stand-ins for ServiceNow's objects.

ServiceNow is where the crew does its work. CivicLoop creates and cancels work orders through the Table API. Whenever the crew changes one, a business rule queues an event and a scheduled job sends it back to us.

## The table

`u_civicloop_work_order`, which extends **Task**, so you get most of the fields for free.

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

There's a second table, `u_civicloop_event`, for events waiting to go out: `u_body` (JSON), `u_state` (waiting, sent, stopped), `u_tries` and `u_last_status`. It's the same outbox idea, just on the ServiceNow side.

## Two gotchas that shaped the client

**A lost reply can create a second work order.** If the create worked but the response never came back, just retrying would make a duplicate. So the worker always searches for our `correlation_id` before it creates anything.

**ServiceNow ignores anything it doesn't recognise.** If you save an unknown field, it's dropped without an error. If you search on an unknown field, the filter is skipped and you get back *any* row. So if someone renamed `correlation_id`, a naive client would attach our request to some random work order. CivicLoop checks that the row it got back actually has our key, and parks the message if it doesn't. There's [a drill](../operations/incidents.md#5-servicenow-renames-a-field) for exactly this.

## API calls

| Purpose | Call |
|---|---|
| Sign in | `POST /oauth_token.do` |
| Find an order | `GET /api/now/table/u_civicloop_work_order?sysparm_query=correlation_id=…` |
| Create an order | `POST /api/now/table/u_civicloop_work_order?sysparm_input_display_value=true` → 201 |
| Cancel an order | `PATCH /api/now/table/u_civicloop_work_order/{sys_id}` with `state` 4 |
| Compare records | `GET` with `correlation_idSTARTSWITHCL-^ORDERBYcorrelation_id`, 500 at a time |

## Connect a real instance

You'll need a free Personal Developer Instance. ServiceNow takes back idle ones, so log in regularly and export your work as an update set.

1. Create the two tables above, and the two groups.
2. Create a user `civicloop.integration` that can read, create and write these two tables and nothing else.
3. Create an OAuth client for CivicLoop with the client-credentials grant, tied to that user.
4. Add the business rule in [`queue-event.js`](../../integrations/servicenow/queue-event.js).
5. Create a REST message `CivicLoop` with a `POST` method `work_order_event` to `https://<your address>/v1/events/work-orders`. Use an OAuth profile with a client from `civicloop create-client servicenow --scope events:work`.
6. Add the scheduled script in [`send-events.js`](../../integrations/servicenow/send-events.js), every 30 seconds.
7. In `.env`, set `WORK_BASE_URL`, `WORK_CLIENT_ID` and `WORK_CLIENT_SECRET`. Restart the worker.
8. Create a request, then accept, start and close its order. Watch the operations page.

**Check these first**, since the simulator can't test them: the integration user doesn't have more access than it needs, and the client-credentials grant is enabled on your release.

---

Previous: [Salesforce](salesforce.md) &nbsp;|&nbsp; Next: [Simulators](simulators.md)
