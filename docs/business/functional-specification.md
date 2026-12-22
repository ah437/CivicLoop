[Docs](../README.md) / [Business analysis](README.md) / **Functional specification**

# Functional specification

What each part does, in enough detail that you could build or test it. The rules themselves are in the [decision tables](decision-tables.md), and message formats are in the [API docs](../architecture/api.md).

## Status

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontFamily": "Segoe UI, Arial, sans-serif", "primaryColor": "#ffffff", "primaryBorderColor": "#1d2758", "primaryTextColor": "#1d2758", "lineColor": "#56608a", "secondaryColor": "#fff1b3", "tertiaryColor": "#f4f6fb", "clusterBkg": "#f4f6fb", "clusterBorder": "#c9d0e6", "edgeLabelBackground": "#ffffff", "actorBkg": "#ffffff", "actorBorder": "#1d2758", "signalColor": "#1d2758", "noteBkgColor": "#fff1b3", "noteBorderColor": "#e2c65a", "activationBkgColor": "#e6eaf6"}}}%%
stateDiagram-v2
    [*] --> Received
    Received --> WithTeam: work order saved, or team accepts
    Received --> Linked: same problem reported earlier
    WithTeam --> InProgress: work starts
    InProgress --> WithTeam: moved to another team
    WithTeam --> WithTeam: moved to another team
    Received --> Closed
    WithTeam --> Closed: outcome given
    InProgress --> Closed: outcome given
    Linked --> Closed: first report closes, or withdrawn
    Closed --> [*]
    WithTeam: With a team
    InProgress: In progress
```

## What each system calls it

| CivicLoop | Salesforce `Status` | ServiceNow `state` | Resident sees |
|---|---|---|---|
| Received | New | | We have your report |
| With a team | Assigned | 1 | A team has your request, or Moved to a different team |
| In progress | Working | 2 | Work has started |
| Linked | Linked | No order | Already reported. We joined the two reports |
| Closed, done | Closed | 3 | Done |
| Closed, not done | Closed | 3 | Closed. The work was not done |
| Closed, withdrawn | Closed | 4 | Closed at your request |
| Needs a supervisor | Assigned, with a flag | 1 or 2 | We are deciding which team should do this |

The mapping is data (`ref.external_status`), so renaming a status in Salesforce doesn't need a code change.

## F1. Open a request

**Starts when** Salesforce sends `case.created`.

1. Check the sender, then the message.
2. If the message number is known, give the first answer again and stop.
3. Look for an open request with the same type and place from the last 14 days. Reports for the same place wait for each other, so ten arriving at once still end up as one job.
4. **Found:** save the report as linked. Don't create a work order.
   **Not found:** give it to the team for that type, or the team the agent chose, and queue a work order.
5. Queue an update to Salesforce with the reference number.

**Result:** one reference number, at most one open work order, and a history line for each step.

## F2. Apply an update from a team

**Starts when** ServiceNow sends an `order.*` event.

1. Check the sender, the message and the message number.
2. Find the work order by our key. If it's unknown, return 404 so the sender tries again.
3. Lock the request, so two updates can't run at the same time.
4. Decide with BR-01 to BR-08.
5. Save the history line whether or not the update was applied.
6. Queue an update to Salesforce if the resident's answer changed. If the request closed, close linked reports too.

**If a rule is broken:** return 422 with the rule and the field. Keep the message so an operator can see it.

## F3. Answer the resident

Six parts, always in this order: a headline, what was reported, what happened, a note from the team if there is one, what to do next, and where to get help. Wording lives in [`wording.py`](../../src/civicloop/wording.py) and in the outcome list.

<img src="../images/copies-cancelled.png" alt="A closed request where the crew found nothing: what happened, the note from the team and what to do next" width="100%">

Never used in the headline, the explanation or the next step: *cancelled*, *duplicate*, *work order*, *division*, *status*, *reassigned*. A test checks this.

## F4. Run the service

| The operator can | The viewer can |
|---|---|
| See stopped, waiting and refused messages, with reasons | The same |
| Find a request by reference, trace number, case or work order | The same |
| Send a stopped message again, or skip it with a reason | No |
| Choose a team after two moves, with a reason | No |

Every change is in the audit log with a name and a time.

## F5. Compare records

Every 15 minutes, read both systems and compare: status, outcome and team in Salesforce, and open or closed and the number of copies in ServiceNow. A difference counts as *on the way* if a message about it is waiting or was sent in the last two minutes. Anything else is treated as a fault.

---

Previous: [Decision tables](decision-tables.md) &nbsp;|&nbsp; Next: [Fit-gap](fit-gap.md)
