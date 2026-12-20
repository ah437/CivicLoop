[Docs](../README.md) / [Business analysis](README.md) / **Change request**

# Change request 01: a reason for unsafe weather

*A worked example of how a change would be assessed. Nobody asked for this one, and it isn't built.*

| | |
|---|---|
| **Request** | Add an outcome for work that was called off because of unsafe weather |
| **Raised by** | Practice case, in the role of Solid Waste dispatch |
| **Reason** | Crews would use *Another reason* and type the same note each time. The resident cannot tell whether to wait or report again |

## Is an outcome the right answer?

An outcome closes a request. But a missed collection still needs doing after a storm. So two different things hide in this request:

1. **The work will still happen, later.** Nothing has closed. This is a delay, and the resident needs a new date.
2. **The work will not happen**, because the next regular collection covers it. This is an outcome.

**Recommendation:** accept part 2, and defer part 1. A delay needs a date from ServiceNow, a new resident message and a rule for when the date passes.

## Impact of part 2

| Area | Change | Effort |
|---|---|---|
| Outcome list | `WEATHER_NEXT_REGULAR`, *not done* family. "The crew could not work safely because of the weather." Next: "Put your bin out on your next collection day." | Small |
| Database | One new migration. Never edit the old one | Small |
| Rules code | None. Outcomes are data | None |
| ServiceNow | Add the code to the list in `queue-event.js`. **If this is missed, the event is sent as *completed* and refused** | Small |
| Salesforce | None. Outcomes are text | None |
| Tests | One row in the closing table. One wording test | Small |
| Documents | Decision tables, acceptance test 05 | Small |
| Power BI | None. New outcomes appear by themselves | None |

**Risk:** the list grows until nobody reads it. Limit it to eight, and remove any reason used in fewer than 1 in 200 closings after a quarter.

**Decision:** part 2 ready to build. Part 1 goes on the [roadmap](../product/roadmap.md) as "Delays with a date".

---

Previous: [Acceptance tests](acceptance-tests.md) &nbsp;|&nbsp; Next: [Traceability](traceability.md)
