[Docs](../README.md) / **Business analysis**

<img src="../images/section-business.svg" alt="Business analysis" width="100%">

Everything here is based on public documents and public data. I haven't done any interviews, so anything marked *assumed* should be checked with someone who actually does the job.

## The problem

Someone reports an issue to 311, and at some point the request closes. If a crew fixed it, that's fine. But if they didn't, the resident often has no way of knowing what happened or what to do next.

| Evidence | Source |
|---|---|
| 51,669 of 500,269 requests in 2025 were cancelled, and the public file has no column for a reason | [City open data](https://open.toronto.ca/dataset/311-service-requests-customer-initiated/), my own count |
| Duplicates are often cancelled, and then the customer can't see progress | [City report, 23 June 2026](https://www.toronto.ca/legdocs/mmis/2026/cc/bgrd/backgroundfile-288660.pdf) |
| When a division hands a request over, the customer often isn't told | Same report |
| Vancouver does publish a closing reason, like *Issue not found or inaccessible* | [Vancouver open data](https://opendata.vancouver.ca/explore/dataset/3-1-1-service-requests/) |

> [!NOTE]
> The City already knows about this. That same report describes a program called Closing the Loop, with reassignment notices and duplicate flagging due by the end of 2026, and clear outcomes for every request by the end of 2027. I'm not claiming CivicLoop spotted something new. It's more about working through what the systems behind that program would actually need to do.

## How it works today

<img src="../images/process-today.svg" alt="Swimlane diagram of today's process, where duplicates and unfinished work end as Cancelled" width="100%">

*Based on the City's report. The loop where teams pass a request back and forth is assumed.*

## How it would work with CivicLoop

<img src="../images/process-proposed.svg" alt="Swimlane diagram of the proposed process, where every path ends with the resident reading what happened" width="100%">

## What changes

| Step | Today | Proposed | What it takes |
|---|---|---|---|
| Second report of a problem | Often cancelled | Joined to the first. Both people get the answer | Matching by type and place, and a field for the link |
| Wrong team | Passed on, often without notice | Same number. The resident sees the move | One number that outlives the work order |
| Two teams disagree | Passed back and forth (assumed) | A supervisor decides after two moves | A counter, a queue and an owner |
| Work not done | Cancelled | Closed with one of four reasons and a next step | A short reason list that crews accept |
| Systems disagree | Found when someone complains (assumed) | Compared every 15 minutes | Access to read both systems |

Honestly, the software isn't the hard part. The hard part is getting every division to agree on one list of reasons and use it honestly. If crews get judged on "not done", they'll start picking "done" instead. A real version of this project would need to start there.

## Goals and scope

| Goal | How it's measured |
|---|---|
| Nobody gets "closed" with no reason | Requests closed without an outcome: 0 |
| One reference number from start to finish | Requests whose number changed: 0 |
| People understand the answer | Share who can tell what happened and what's next. [Not measured yet](../product/wording-test.md) |

**In scope:** two request types, two teams, the messages between the case system and the work-order system, the resident's answer, and the operator's tools.

**Out of scope:** taking reports, crew scheduling, resident accounts, email and text messages, and the City's real systems.

## Who's affected

| Who | Wants | Worry | Involve them in |
|---|---|---|---|
| Resident | To know what happened | Having to report it again | Wording and usability |
| 311 agent | One screen that answers the caller | More fields to fill in | Field mapping, acceptance |
| Crew and dispatcher | Clear work, and less paperwork | Having to write long notes | The reason list. That's why only one reason needs a note |
| Division manager | Fair numbers | Being judged on "not done" | Outcome names and reports |
| Supervisor | Fewer arguments between teams | Extra decisions | The rule for two moves |
| Operator | To see failures before others do | Alerts at night | Runbook and drills |
| Privacy and security staff | Little personal data | Notes that name people | Note guidance, access rules |

These roles are pieced together from public documents. I didn't talk to anyone in these roles.

## Comparing the rules

`civicloop process-test` runs the same 2,000 invented cases through both sets of rules.

| | Today | Proposed |
|---|---|---|
| Kept one reference number | 1,634 | 2,000 |
| Told why it closed | 1,421 | 2,000 |

Don't read too much into the 2,000s. The proposed rules score perfectly because that's what they were designed to do. The useful part is seeing how many cases each rule affects.

The cancelled share comes from the 2025 file. The shares for duplicates (10%) and wrong-team cases (8%) are assumptions, since nobody publishes them. None of this is a prediction of how 311 would actually perform.

## Assumptions

| # | Assumption | If it's wrong |
|---|---|---|
| A1 | Type and place are enough to spot a duplicate | Two different problems on the same corner get joined. Someone would have to split them, and that's [not built](../product/roadmap.md#maybe-later) |
| A2 | Crews can choose a reason on site | Reasons get picked later by someone who wasn't there |
| A3 | Both systems can send events when something changes | Without events, CivicLoop would have to poll them, and updates would be slower |
| A4 | 14 days is a sensible window | Too short and it misses duplicates. Too long and it joins new problems to old ones. It's a setting, not hard-coded |

---

Previous: [Wording review](../product/wording-review.md) &nbsp;|&nbsp; Next: [Requirements](requirements.md)
