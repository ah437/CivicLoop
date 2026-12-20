# Problem and processes

**Sources:** public documents and public data only. No interviews yet, so anything marked *assumed* needs checking with someone who does the work.

## The problem

A resident reports something to 311, and later the request closes. If the crew fixed it, the resident can see that. If not, the resident often cannot tell what happened, or what to do next.

| Evidence | Source |
|---|---|
| 51,669 of 500,269 requests in 2025 were cancelled. The public file has no column for a reason | [City open data](https://open.toronto.ca/dataset/311-service-requests-customer-initiated/), counted by this project |
| Duplicate requests are often cancelled, and customers then cannot see progress | [City report, 23 June 2026](https://www.toronto.ca/legdocs/mmis/2026/cc/bgrd/backgroundfile-288660.pdf) |
| When a division passes a request on, customers are often not told | Same report |
| Vancouver publishes a closing reason, such as *Issue not found or inaccessible* | [Vancouver open data](https://opendata.vancouver.ca/explore/dataset/3-1-1-service-requests/) |

**Be fair to the City.** The same report describes a programme called Closing the Loop. It plans reassignment notices and duplicate flagging by the end of 2026, and clear outcomes for every request by the end of 2027. This project does not claim to have found something the City missed. It works out, in detail, what the systems underneath would have to do.

## Goals and scope

| Goal | Measure |
|---|---|
| Nobody is left with "closed" and no reason | Requests closed without an outcome: 0 |
| One reference number from start to end | Requests whose number changed: 0 |
| People understand the answer | Share who can say what happened and what to do next. [Not measured yet](../product/wording-test.md) |

**In scope:** two request types, two teams, the messages between the case system and the work-order system, the resident's answer, and the operator's tools.
**Out of scope:** taking reports, crew scheduling, resident accounts, email and text messages, and the City's real systems.

## Who is affected

| Who | Wants | Worry | Involve them in |
|---|---|---|---|
| Resident | To know what happened | Having to report it again | Wording and usability |
| 311 agent | One screen that answers the caller | More fields to fill in | Field mapping, acceptance |
| Crew and dispatcher | Clear work, and less paperwork | Being made to write essays | Reason list. That is why a note is needed for one reason only |
| Division manager | Fair numbers | Being judged on "not done" | Outcome names and reports |
| Supervisor | Fewer arguments between teams | Extra decisions | The rule for two moves |
| Operator | To see failures before others do | Alerts at night | Runbook and drills |
| Privacy and security staff | Little personal data | Notes that name people | Note guidance, access rules |

These are roles, worked out from public documents. No real person was consulted.

## Today

*Built from the City's report. Steps in italics are assumed.*

```mermaid
flowchart LR
    subgraph Resident
        A([Reports a problem]) 
        Z1([Sees Completed])
        Z2([Sees Cancelled, wonders why])
        Z3([Reports it again])
    end
    subgraph Agent[311]
        B[Opens a request]
    end
    subgraph Division
        C{Already reported?}
        D{Our work?}
        E{Could the crew do it?}
        F[Does the work]
        X[Cancels the request]
        G[Passes it on, without telling the resident]
    end
    A --> B --> C
    C -- yes --> X
    C -- no --> D
    D -- no --> G --> D
    D -- yes --> E
    E -- yes --> F --> Z1
    E -- no --> X --> Z2 --> Z3 --> B
```

## Proposed

```mermaid
flowchart LR
    subgraph Resident
        A([Reports a problem])
        Z([Reads what happened, why, and what to do next])
    end
    subgraph Service[CivicLoop]
        C{Same problem, same place, last 14 days?}
        L[Join the reports. One job]
        M{Moved twice already?}
        R[Same number, new work order]
        O{Reason given?}
        Q[Refuse, and say what is missing]
    end
    subgraph Division
        D{Our work?}
        F[Closes with an outcome]
    end
    subgraph Supervisor
        S[Chooses the team]
    end
    A --> C
    C -- yes --> L --> Z
    C -- no --> D
    D -- no --> M
    M -- no --> R --> D
    M -- yes --> S --> D
    D -- yes --> F --> O
    O -- no --> Q --> F
    O -- yes --> Z
```

## What changes

| Step | Today | Proposed | What it takes |
|---|---|---|---|
| Second report of a problem | Often cancelled | Joined to the first. Both people get the answer | Matching by type and place, and a field for the link |
| Wrong team | Passed on, often without notice | Same number. The resident sees the move | One number that outlives the work order |
| Two teams disagree | *Passed back and forth* | A supervisor decides after two moves | A counter, a queue and an owner |
| Work not done | Cancelled | Closed with one of four reasons and a next step | A short reason list that crews accept |
| Systems disagree | *Found when someone complains* | Compared every 15 minutes | Access to read both systems |

**The hardest part is not software.** It is getting every division to agree on the reason list, and to use it honestly. A crew that is judged on "not done" will pick "done". Any real project should start there.

## Comparing the rules

`civicloop process-test` sends the same 2,000 invented cases through both sets of rules.

| | Today's handling | Proposed rules |
|---|---|---|
| Kept one reference number | 1,634 | 2,000 |
| Told the reason it closed | 1,421 | 2,000 |

**Read this with care.** The proposed rules score 2,000 because they are written to. What the test shows is how many cases each rule touches. The cancelled share comes from the 2025 file. The shares of duplicates (10%) and wrong-team cases (8%) are assumptions, because nobody publishes them. It does not predict how 311 would perform.

## Assumptions and risks

| # | Assumption | If it is wrong |
|---|---|---|
| A1 | Type and place are enough to spot a duplicate | Two different problems on one corner get joined. An operator would need to split them, which is [not built](../product/roadmap.md) |
| A2 | Crews can choose a reason on site | Reasons get chosen later by someone who was not there |
| A3 | Both systems can send events when something changes | Without events, CivicLoop would have to ask regularly, and answers would be slower |
| A4 | 14 days is a sensible window | Too short misses duplicates. Too long joins new problems to old ones. It is a setting, not code |
