[Docs](../README.md) / **Business analysis**

<img src="../images/section-business.svg" alt="Business analysis" width="100%">

Everything here comes from public documents and public data. There haven't been any interviews, so anything marked *assumed* should be checked with someone who does the job.

## The problem

Somebody reports an issue to 311, and later the request closes. If a crew fixed it, great. If they didn't, the resident often can't tell what happened or what to do now.

| Evidence | Source |
|---|---|
| 51,669 of 500,269 requests in 2025 were cancelled, and the public file has no column for a reason | [City open data](https://open.toronto.ca/dataset/311-service-requests-customer-initiated/), counted by this project |
| Duplicates are often cancelled, and then the customer can't see progress | [City report, 23 June 2026](https://www.toronto.ca/legdocs/mmis/2026/cc/bgrd/backgroundfile-288660.pdf) |
| When a division hands a request over, the customer often isn't told | Same report |
| Vancouver does publish a closing reason, like *Issue not found or inaccessible* | [Vancouver open data](https://opendata.vancouver.ca/explore/dataset/3-1-1-service-requests/) |

> [!NOTE]
> The City already knows about this. That same report describes a program called Closing the Loop, with reassignment notices and duplicate flagging due by the end of 2026 and clear outcomes for every request by the end of 2027. CivicLoop isn't claiming to have spotted something new. It works through what the systems behind that would actually need to do.

## How it works today

<img src="../images/process-today.svg" alt="Swimlane diagram of today's process, where duplicates and unfinished work end as Cancelled" width="100%">

*Built from the City's report. The loop where teams pass a request back and forth is assumed.*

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

The software isn't the hard part. Getting every division to agree on one list of reasons, and to use it honestly, is. A crew that gets judged on "not done" will start picking "done". Any real version of this project should start there.

## Goals and scope

| Goal | How it's measured |
|---|---|
| Nobody's left with "closed" and no reason | Requests closed without an outcome: 0 |
| One reference number from start to finish | Requests whose number changed: 0 |
| People understand the answer | Share who can say what happened and what's next. [Not measured yet](../product/wording-test.md) |

**In scope:** two request types, two teams, the messages between the case system and the work-order system, the resident's answer, and the operator's tools.

**Out of scope:** taking reports, crew scheduling, resident accounts, email and text messages, and the City's real systems.

## Who's affected

| Who | Wants | Worry | Involve them in |
|---|---|---|---|
| Resident | To know what happened | Having to report it again | Wording and usability |
| 311 agent | One screen that answers the caller | More fields to fill in | Field mapping, acceptance |
| Crew and dispatcher | Clear work, and less paperwork | Being made to write essays | The reason list. It's why only one reason needs a note |
| Division manager | Fair numbers | Being judged on "not done" | Outcome names and reports |
| Supervisor | Fewer arguments between teams | Extra decisions | The rule for two moves |
| Operator | To see failures before others do | Alerts at night | Runbook and drills |
| Privacy and security staff | Little personal data | Notes that name people | Note guidance, access rules |

These are roles pieced together from public documents. No actual person was consulted.

## Comparing the rules

`civicloop process-test` runs the same 2,000 invented cases through both sets of rules.

| | Today | Proposed |
|---|---|---|
| Kept one reference number | 1,634 | 2,000 |
| Told why it closed | 1,421 | 2,000 |

Don't read too much into the 2,000s. The proposed rules score perfectly because they were written to. What's useful is seeing how many cases each rule touches.

The cancelled share comes from the 2025 file. The shares for duplicates (10%) and wrong-team cases (8%) are assumptions, because nobody publishes them. None of this predicts how 311 would perform.

## Assumptions

| # | Assumption | If it is wrong |
|---|---|---|
| A1 | Type and place are enough to spot a duplicate | Two different problems on one corner get joined. Somebody would have to split them, and that's [not built](../product/roadmap.md#maybe-later) |
| A2 | Crews can choose a reason on site | Reasons get chosen later by someone who was not there |
| A3 | Both systems can send events when something changes | Without events, CivicLoop would have to ask regularly, and answers would be slower |
| A4 | 14 days is a sensible window | Too short misses duplicates. Too long joins new problems to old ones. It is a setting, not code |

---

Previous: [Wording review](../product/wording-review.md) &nbsp;|&nbsp; Next: [Requirements](requirements.md)
