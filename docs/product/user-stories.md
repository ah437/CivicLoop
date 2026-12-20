[Docs](../README.md) / [Product](README.md) / **User stories**

# User stories

What each story needs, how to tell it's done, and what was left out on purpose. [Traceability](../business/traceability.md) links each requirement to its tests.

## 1. I know why it closed

**As** a resident whose request was closed without work, **I want** to know why, **so that** I can decide what to do.

- Given a crew closes a request without doing the work, when they give no reason, then the system refuses and says what is missing.
- Given they choose *Not found*, then I read what that means, the crew's note if there is one, and what to do next.
- The answer never uses *cancelled*, *work order* or *division*.

**Left out:** a place to argue with the decision. Someone would have to read and answer those, which makes it a service, not a screen.
**Size:** 3 points. **Built.** FR-04, FR-05, FR-11

## 2. I only report it once

**As** someone reporting a problem others have seen, **I want** to hear the result too, **so that** I do not have to report it again.

- Given an open request for the same problem and place in the last 14 days, when I report it, then my report is joined, not cancelled.
- I get my own reference number, and I am told about the first one.
- When the first report closes, mine closes with the same answer.
- If the first person withdraws while I still need it, the request stays open.

**Left out:** separating two reports that were joined by mistake.
**Size:** 5 points. **Built.** FR-08, FR-10

## 3. My number keeps working

**As** a resident whose request went to the wrong team, **I want** my number to stay the same, **so that** I am not lost between teams.

- Given a team says the work belongs to another team, then the request moves and my number does not change.
- I can see that it moved and who has it now.
- Given it has moved twice, then a supervisor decides, and I am told that this is happening.

**Left out:** a deadline for the supervisor.
**Size:** 5 points. **Built.** FR-06, FR-09

## 4. Crews are not slowed down

**As** a crew member, **I want** to close a job in a few seconds, **so that** I can get to the next one.

- I choose from a short list. I write a note only if I choose *Another reason*.
- If I tap twice, or lose signal and it sends later, nothing breaks.

**Left out:** the crew's own screen. They stay in ServiceNow.
**Size:** 3 points. **Built, against the simulator.** FR-05, FR-07

## 5. I find out before residents do

**As** the operator, **I want** to see failures with their cause and fix them, **so that** nobody waits for an update that will never come.

- A stopped message shows the request, the reason and how many others wait behind it.
- I can send it again, or skip it with a reason. Either is recorded with my name.
- I can find everything about one request from any of its numbers.

**Left out:** alerts to a phone. There's a script that can call a webhook.
**Size:** 5 points. **Built.** FR-12, FR-13

## 6. I know when to expect it

**As** a resident who is waiting, **I want** an expected date, **so that** I know when to worry.

- Given a team sets or changes a date, then I see the new date and why it changed.
- Given the date passes, then I am told, and so is the team.

**Not built.** It needs dates that teams actually trust, and a wrong date is worse than none.
**Size:** 8 points. On the [roadmap](roadmap.md)

---

Previous: [Product](README.md) &nbsp;|&nbsp; Next: [Roadmap](roadmap.md)
