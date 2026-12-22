[Docs](../README.md) / [Business analysis](README.md) / **Decision tables**

# Decision tables

All the business rules, written out so you can check them without reading any code. [`rules.py`](../../src/civicloop/rules.py) implements them and [`test_rules.py`](../../tests/test_rules.py) tests every row.

These are my proposals, not City policy.

## BR-01: allowed status changes

| From | To |
|---|---|
| Received | With a team, In progress, Linked, Closed |
| With a team | In progress, Closed |
| In progress | With a team (only by moving to another team), Closed |
| Linked | Closed |
| Closed | Nothing |

## BR-02 and BR-04: closing a request

| Event | Outcome | Note | Result |
|---|---|---|---|
| Completed | None | Any | Refuse: `outcome_required` |
| Completed | Work done, or already fixed | Optional | Close |
| Completed | A "not done" reason | Any | Refuse: `outcome_not_allowed` |
| Cancelled | None | Any | Refuse: `outcome_required` |
| Cancelled | Not found, not City property, or not enough detail | Optional | Close |
| Cancelled | Another reason | None | Refuse: `note_required` |
| Cancelled | Another reason | Given | Close |
| Cancelled | A "done" outcome | Any | Refuse: `outcome_not_allowed` |
| Either | Not on the list | Any | Refuse: `unknown_outcome` |

## BR-05: the same problem reported twice

| Same type | Same place | First one still open | Within 14 days | Result |
|---|---|---|---|---|
| Yes | Yes | Yes | Yes | Join. Close both with the same outcome |
| Yes | Yes | Yes | No | New request |
| Yes | Yes | No | Any | New request. The problem may have come back |
| Yes | No | Any | Any | New request |
| No | Any | Any | Any | New request |

## BR-06 and BR-07: the wrong team

| New team given | Different from now | Reason given | Moves so far | Result |
|---|---|---|---|---|
| No | | | | Refuse: `target_required` |
| Yes | No | | | Refuse: `same_division` |
| Yes | Yes | No | | Refuse: `reason_required` |
| Yes | Yes | Yes | 0 or 1 | Move. Same number, new work order |
| Yes | Yes | Yes | 2 or more | Ask a supervisor |

## BR-08: messages that repeat or arrive late

| Message number seen before | Work order | Newer than the last one applied | Result |
|---|---|---|---|
| Yes | Any | Any | Give the first answer again. Change nothing |
| No | Replaced by a move | Any | Keep, do not apply. If that team is working again, cancel its order again |
| No | Request is closed | Any | Keep, do not apply |
| No | Open | No | Keep, do not apply |
| No | Open | Yes | Apply |

A message that was **refused** doesn't count as seen, so once it's fixed it can be sent again with the same ID.

## BR-09: the resident changes their mind

| Request | Other reports joined to it | Result |
|---|---|---|
| Open | None | Close as withdrawn. Cancel the work order |
| Open | One or more | Refuse: `others_depend`. Someone else still needs it |
| Closed | Any | Keep, do not apply |

## The outcome list

| Code | Resident reads | What to do next |
|---|---|---|
| `WORK_DONE` | A crew visited and finished the work. | If the problem is still there, report it again and mention this reference number. |
| `ALREADY_FIXED` | A crew visited and found the problem had already been fixed. | You do not need to do anything. |
| `NOT_FOUND` | A crew visited but could not find the problem. No work was done. | If it is still there, report it again with a nearby address or landmark. |
| `NOT_CITY_PROPERTY` | The problem is on private property, so the City cannot do this work. | Contact the property owner or manager. |
| `NEED_MORE_DETAIL` | The team could not act because the report did not say exactly where or what the problem is. | Report it again with the exact location and a short description. |
| `OTHER_REASON` | The team closed this request without doing the work. | Read the note from the team. |
| `WITHDRAWN` | You asked to cancel this request. | You do not need to do anything. |

I started from Vancouver's published reasons. Their list has some overlap and some internal jargon, like *Closed automatically and sent to service group*. This one is shorter, and every reason comes with a next step.

---

Previous: [Requirements](requirements.md) &nbsp;|&nbsp; Next: [Functional specification](functional-specification.md)
