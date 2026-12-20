[Docs](../README.md) / [Business analysis](README.md) / **Requirements**

# Requirements

Every requirement has at least one test. [Traceability](traceability.md) shows which, and CI fails if one is missing.

**Priority:** *Must* = the demonstration fails without it. *Should* = the service is harder to run without it.

## Functional

| ID | Requirement | Why | Priority |
|---|---|---|---|
| FR-01 | Accept a new report from the CRM and give it one reference number. | The resident needs one thing to quote. | Must |
| FR-02 | Create one work order for the right team. | A crew only sees its own system. | Must |
| FR-03 | Move a request only through allowed statuses, and show the same status in both systems. | Two different answers are worse than a late one. | Must |
| FR-04 | Close a request only with an outcome. | "Closed" alone does not tell anyone what happened. | Must |
| FR-05 | Close without doing the work only with a reason from the approved list. "Another reason" needs a note. | 51,669 requests in Toronto's 2025 file are cancelled, with no reason in the file. | Must |
| FR-06 | Keep the reference number when a request moves to another team. | The resident should not have to start again. | Must |
| FR-07 | Ignore messages that arrive twice, late or out of order, and keep them in the history. | Real systems send messages again when a reply is lost. | Must |
| FR-08 | Join reports of the same problem at the same place within 14 days, and close them together. | One job, and an answer for everyone who reported it. | Must |
| FR-09 | Ask a supervisor to decide when a request has moved twice. | Stops two teams playing ping-pong with a request. | Should |
| FR-10 | Let a resident withdraw a request, unless other reports depend on it. | Saves a wasted visit. | Should |
| FR-11 | Tell the resident what happened, why, and what to do next, in plain words. | This is the whole point. | Must |
| FR-12 | Let an operator find a stopped or refused message, see why, and send it again or skip it. | Failures need an owner and a button. | Must |
| FR-13 | Compare records with both systems every 15 minutes and report what differs. | Finds faults that no message reports. | Should |
| FR-14 | Let someone see the demonstration when the service is not running. | Reviewers open the link at any time. | Should |
| FR-15 | Give Power BI tidy views that do not depend on the tables. | Tables can change without breaking the report. | Should |
| FR-16 | Show how real requests end in Toronto and Vancouver, from public data. | Evidence for the problem. | Should |

## Non-functional

| ID | Requirement | Target |
|---|---|---|
| NFR-01 | No update lost and no work order created twice. | 0 of 2,000 cases, with repeated and shuffled messages and 30% of calls failing |
| NFR-02 | Keep trying after a failure that can pass, and stop after one that cannot. | 6 tries, then a person is asked |
| NFR-03 | Send updates quickly under normal load. | 95% within 60 seconds at 20 reports a minute |
| NFR-04 | Give a clear answer when a part is down. | 503 with a time to try again, never a blank page |
| NFR-05 | Let each person and system do only its own job. | Every refusal tested |
| NFR-06 | End a person's access as soon as it is removed. | Their next click |
| NFR-07 | Follow one request through every system with one number, and notice outages. | Found by trace number; outage recorded within 1 minute |
| NFR-08 | Come back after losing the server. | Under 60 minutes, losing at most 1 day of data |

---

Previous: [Business analysis](README.md) &nbsp;|&nbsp; Next: [Decision tables](decision-tables.md)
