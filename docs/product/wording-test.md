[Docs](../README.md) / [Product](README.md) / **Wording test**

# Wording test

> [!NOTE]
> The online test is built and ready. **No real people have taken it yet**, so there are no findings. The answers in the Power BI sample are made up, flagged `SAMPLE`, and disappear from live data after the first real answer.

**The question:** after reading the answer once, can someone say what happened to the request and what to do next?

## What's being compared

Nobody sees both versions of the same scenario.

| Scenario | Today: what the public file would say | Version C: what the product shows |
|---|---|---|
| Work gets done | Completed | **Done.** A crew visited and finished the work. If the problem is still there, report it again and mention this reference number. |
| Crew finds nothing | Cancelled | **Closed. The work was not done.** A crew visited but could not find the problem. No work was done. If it is still there, report it again with a nearby address or landmark. |
| Two people report it | Cancelled, in many cases | **Already reported. We joined the two reports.** Someone reported this problem before you. You do not need to do anything. You will get the same answer as the first report. |
| Wrong team | In Progress | **Moved to a different team.** Your request first went to another team. The water team has it now. Your reference number stays the same. |

### Version A, for comparison

Version A is what a system tends to say when nobody edits it. It was written as a baseline, and CivicLoop has never used it.

| Part | Version A | What is wrong with it |
|---|---|---|
| Not done | "Request cancelled: asset not located" | *Asset* and *cancelled* are internal words. It does not say a crew went |
| Linked | "Marked as duplicate of CL-2026-001001" | Sounds like being dismissed. It does not say whether work continues |
| Moved | "Reassigned to Toronto Water" | Does not say whether the resident has to do anything |

## The online test

`wording-test.html` on any running copy of CivicLoop. It takes about 3 minutes and works on a phone.

1. Each person gets a random code. Odd codes read CivicLoop's wording, even codes read today's public status, so the groups stay even.
2. They read one message, it disappears, and they answer from memory: what happened, what would you do next, and how sure are you.
3. The server scores it. The page never receives the right answers.
4. At the end it asks if they've reported a problem before, if they already knew the project, and what they'd change.

People who already knew CivicLoop are left out of the results. No name, contact detail or address is saved with the answers.

```bash
docker compose run --rm setup civicloop wording-results      # counts by case and wording, then comments
```

Share the link and say only: "I'm testing some messages for a school project, it takes 3 minutes." Saying more gives the answer away.

**What it can't do:** multiple choice is easier than explaining in your own words, so expect higher scores than a live session would give. If a message scores badly here, it's bad. If it scores well, check it with the script below.

## Who to test with

- **Six people per round** who've reported something to a city or a landlord before. Not classmates from the same course, and nobody who's seen the project.
- **15 minutes each**, in person or on a call with screen sharing.
- **Open with:** "I'm testing the wording, not you. There are no wrong answers, and you can stop any time."
- **Use a code like P03 in your notes, never a name.** Ask before recording, and delete recordings once the notes are done. If it's for a course, check your school's rules on research with people.

## Script for a live session

For each scenario, show the resident copy for 20 seconds, then hide it.

1. "What happened to this request?"
2. "What would you do next, if anything?"
3. "How sure are you: very, somewhat, or not?"
4. After the last one: "Was there a word you'd change?"

Don't explain anything, and try not to nod.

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

## What to do with the results

| Result for a scenario | Next step |
|---|---|
| 5 or 6 correct, nobody confidently wrong | Keep it |
| 3 or 4 correct | Change one thing, test again in round two |
| 2 or fewer, or 2 confidently wrong | Start over |
| People also understand plain *Cancelled* | The problem might be smaller than it looks. Say so, and [rethink](README.md#where-it-fits) |

Six people will find the big problems. They won't prove a percentage.

---

Previous: [Roadmap](roadmap.md) &nbsp;|&nbsp; Next: [Wording review](wording-review.md)
