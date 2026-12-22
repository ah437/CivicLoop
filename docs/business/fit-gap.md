[Docs](../README.md) / [Business analysis](README.md) / **Fit-gap**

# Fit-gap

Could Salesforce and ServiceNow just do this on their own? Partly. This page compares what they do out of the box with what the [requirements](requirements.md) need. It's based on the product docs, not on input from the vendors or a live system.

| Need | Salesforce | ServiceNow | Gap | Filled by |
|---|---|---|---|---|
| Take a report, with an owner and a status | Fits | Fits | None | Product |
| One reference number in both | Case number | Task number | Two numbers, and a new order gets a new one | CivicLoop's reference |
| Reason needed to close | Validation rule | Data policy or UI policy | Each can do it alone. Nothing keeps the two lists the same | One list in CivicLoop, plus a validation rule |
| Join duplicate reports | Duplicate rules compare fields on one record type, and case merge exists | Parent and child tasks | Neither sees the other's records | BR-05 |
| Move to another team, same number | Reassign the owner | Change the assignment group | The resident's side is not told | BR-06 |
| Send changes to the other system | Platform events, Apex, Flow | Business rules, Flow Designer, IntegrationHub | Both can send. Neither handles repeats, late messages and lost replies from end to end | Inbox and outbox |
| Show what happened to one request in both | Case history | Activity log | Two histories | CivicLoop's history and trace number |
| See and repair failed messages | Apex job list | Outbound HTTP log | Two lists, and no link to the request | Operations page |
| Plain answer for the resident | Email templates | Notifications | Words exist, reasons do not arrive | Wording from the outcome |

## Options

| Option | For | Against |
|---|---|---|
| **A. Connect the two directly** with Flow and IntegrationHub | No new service to run. Vendor support | Rules split across two products. Repeats and late messages are still yours to solve. A third system means starting again |
| **B. An integration platform**, such as MuleSoft or Azure Logic Apps | Ready-made connectors and monitoring | Licence cost. Business rules end up in diagrams that are hard to test |
| **C. A small service in the middle** (chosen) | Rules in one place with tests. One history. A new system is a new connector | Someone must run it. It can fail too, so it needs a runbook |

**I went with option C because the point of this project is to understand the problem**, and C keeps every part of it visible. A city that already pays for an integration platform should seriously look at B first. The rules, the outcome list and the tests would all still carry over.

## What needs a release, and what doesn't

| Change | Who can make it |
|---|---|
| Wording of an outcome, the 14-day window, the number of moves, a status name | Data change. No release |
| A new team or request type | Data change, plus a group in ServiceNow and a value in Salesforce |
| A new outcome | Data change, plus the list in the ServiceNow business rule. See the [change request](change-request-01.md) |
| A new rule or a new system | Code, tests and a release |

---

Previous: [Functional specification](functional-specification.md) &nbsp;|&nbsp; Next: [Acceptance tests](acceptance-tests.md)
