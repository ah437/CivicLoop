[Docs](../README.md) / [Business analysis](README.md) / **Acceptance tests**

# Acceptance tests

Twenty checks for someone on the business side to run manually. They're all covered by automated tests too, but an automated test can't tell you whether the answer is actually *good*.

> [!IMPORTANT]
> Nothing here has been signed off yet. The last column stays empty until someone who didn't build this runs them.

**Setup:** start the app, then open the demo in one tab and the operations page in another. In the five demo scenarios, the crew's steps happen automatically. For everything else, use the interactive API page at `/api-docs`.

| # | Requirement | Do this | Expect | Result |
|---|---|---|---|---|
| 01 | FR-01, 11 | Run *Work gets done* | One reference number on all three copies. The resident copy ends with *Done* | |
| 02 | FR-07 | In the same run, find the last ServiceNow message on the pink copy | Arrived 2 times, applied once | |
| 03 | FR-08 | Run *Two people report it* | The second person is told about the first report, and gets the same answer when it closes | |
| 04 | FR-08 | Open the second request on the operations page | No work order was created for it | |
| 05 | FR-05, 11 | Run *The crew finds nothing* | *The work was not done*, the reason, the crew's note and what to do next. The word *cancelled* is not used in the answer | |
| 06 | FR-06 | Run *It goes to the wrong team* | The number never changes. The resident sees the move | |
| 07 | FR-07 | In the same run, find the crossed-out step on the yellow copy | The old team's late message was kept, with a reason, and changed nothing | |
| 08 | NFR-02 | Run *A system is down* | Three failed tries, then one that works. The resident sees no error | |
| 09 | FR-04 | Send `order.completed` with no outcome | Refused, rule BR-02, and the field is named | |
| 10 | FR-05 | Send `order.cancelled` with `OTHER_REASON` and no note | Refused: a note is needed | |
| 11 | FR-05 | Send test 10 again, same `message_id`, with a note | Accepted, and the note shows on the resident copy | |
| 12 | FR-12 | Look at *Refused messages* after test 09 | The message is there with its reason | |
| 13 | FR-09 | Move one request three times | The third move waits for a supervisor. The resident reads *We are deciding which team should do this* | |
| 14 | FR-09 | Choose a team on the operations page | The request moves on. The number is the same | |
| 15 | FR-10 | Withdraw a request with a linked report | Refused: someone else still needs it | |
| 16 | FR-10 | Withdraw a request with none | Closed at your request. The work order is cancelled | |
| 17 | FR-12 | Run `python scripts/drill.py renamed` and watch the operations page | One stopped message, with a reason you can act on | |
| 18 | NFR-05 | Sign in as a viewer and open a stopped message | No buttons to change anything | |
| 19 | NFR-06 | Switch that viewer off from the command line, then click | Signed out at once | |
| 20 | FR-16 | Open *Real outcomes* | 500,269 requests and 51,669 cancelled, with the source | |

## Questions for the tester

1. Without looking back, what happened to the request in test 05? What would you do next?
2. Which word or sentence would you change first?
3. What would you need to see before you used this at work?

---

Previous: [Fit-gap](fit-gap.md) &nbsp;|&nbsp; Next: [Change request](change-request-01.md)
