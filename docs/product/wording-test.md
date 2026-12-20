# Wording test

**Status: ready to run. No session has taken place.** The answers in the Power BI report are invented, marked `SAMPLE`, and must be deleted before the first real one is added.

## Question

After reading the answer once, can someone say what happened to the request and what to do next?

## What is compared

Nobody sees both versions of the same scenario.

| Scenario | Today: what the public file would say | Version B: what the demo shows |
|---|---|---|
| Work gets done | Completed | **Done.** A crew visited and finished the work. If the problem is still there, report it again and mention this reference number. |
| Crew finds nothing | Cancelled | **Closed. The work was not done.** A crew visited but could not find the problem. No work was done. If it is still there, report it again with a nearby address or landmark. |
| Two people report it | Cancelled, in many cases | **Already reported. We joined the two reports.** Someone reported this problem before you. You do not need to do anything. You will get the same answer as the first report. |
| Wrong team | In Progress | **Moved to the right team.** Your request first went to a different team. The water team has it now. Your reference number stays the same. |

## Version A, written for comparison

Version A is the kind of wording a system produces when nobody edits it. It was written to compare against, and the service has never used it.

| Part | Version A | What is wrong with it |
|---|---|---|
| Not done | "Request cancelled: asset not located" | *Asset* and *cancelled* are internal words. It does not say a crew went |
| Linked | "Marked as duplicate of CL-2026-001001" | Sounds like being dismissed. It does not say whether work continues |
| Moved | "Reassigned to Toronto Water" | Does not say whether the resident has to do anything |

## Who and how

- **6 people for each round**, who have reported something to a city or a landlord. Not classmates from the same course, and nobody who has seen the project.
- **15 minutes each**, in person or on a call with a shared screen.
- **Say first:** "I am testing the wording, not you. There are no wrong answers. You can stop at any time."
- **Write down** a code such as P03, never a name. Ask before recording anything, and delete recordings after making notes. Follow your school's rules for research with people if this is for a course.

## Script

For each scenario, show the resident copy for 20 seconds, then hide it.

1. "What happened to this request?"
2. "What would you do next, if anything?"
3. "How sure are you: very, somewhat, or not?"
4. After the last one: "Was there a word you would change?"

Do not explain, and do not nod.

## Scoring

| Answer | Score |
|---|---|
| Both parts right | `CORRECT` |
| "I don't know", or only partly right and not sure | `UNSURE` |
| Wrong, and *very* or *somewhat* sure | `CONFIDENT_WRONG` |

```sql
DELETE FROM product.test_answer WHERE data_class = 'SAMPLE';
INSERT INTO product.test_answer (round, participant, scenario, wording_version, answer, seconds, data_class)
VALUES (1, 'P01', 'cancelled', 'B', 'CORRECT', 18, 'REAL');
```

## What each result means

| Result in a scenario | Do |
|---|---|
| 5 or 6 correct, and nobody confidently wrong | Keep it |
| 3 or 4 correct | Change one thing, and test it in round two |
| 2 or fewer, or 2 confidently wrong | Write it again from the beginning |
| People also understand *Cancelled* on its own | The problem may be smaller than it looks. Say so, and [think again](strategy.md#position) |

Six people find the big problems. They do not prove a percentage.
