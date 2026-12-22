[Docs](../README.md) / [Product](README.md) / **Wording test**

# Wording test

> [!NOTE]
> The online test is built and ready. **No real people have taken it yet**, so there are no findings. The answers in the Power BI sample are made up, flagged `SAMPLE`, and disappear from live data after the first real answer.

**What I'm trying to find out:** after reading the answer once, can someone tell what happened to their request and what to do next?

## What's being compared

Each person only sees one version of a given scenario.

| Scenario | Today: what the public file would say | Version C: what the product shows |
|---|---|---|
| Work gets done | Completed | **Done.** A crew visited and finished the work. If the problem is still there, report it again and mention this reference number. |
| Crew finds nothing | Cancelled | **Closed. The work was not done.** A crew visited but could not find the problem. No work was done. If it is still there, report it again with a nearby address or landmark. |
| Two people report it | Cancelled, in many cases | **Already reported. We joined the two reports.** Someone reported this problem before you. You do not need to do anything. You will get the same answer as the first report. |
| Wrong team | In Progress | **Moved to a different team.** Your request first went to another team. The water team has it now. Your reference number stays the same. |

### Version A, for comparison

Version A is the kind of thing a system says when nobody edits the wording. I wrote it as a baseline, and CivicLoop has never actually used it.

| Part | Version A | What's wrong with it |
|---|---|---|
| Not done | "Request cancelled: asset not located" | *Asset* and *cancelled* are internal jargon, and it doesn't say a crew went out |
| Linked | "Marked as duplicate of CL-2026-001001" | Sounds like you're being brushed off, and doesn't say whether the work is still happening |
| Moved | "Reassigned to Toronto Water" | Doesn't say whether the resident needs to do anything |

## The online test

It's at `wording-test.html` on any running copy of CivicLoop. It takes about 3 minutes and works on mobile.

1. Each person gets a random code. Odd codes see CivicLoop's wording and even codes see today's public status, which keeps the groups balanced.
2. They read one message, it disappears, and they answer from memory: what happened, what would you do next, and how sure are you.
3. The server does the scoring, so the page never gets the right answers.
4. At the end it asks whether they've reported a problem before, whether they already knew about the project, and what they'd change.

Anyone who already knew about CivicLoop gets left out of the results. No names, contact details or addresses are saved with the answers.

```bash
docker compose run --rm setup civicloop wording-results      # counts by case and wording, then comments
```

When you share the link, just say: "I'm testing some messages for a school project, it takes 3 minutes." Saying any more gives the answer away.

**Limitations:** multiple choice is easier than explaining in your own words, so expect higher scores than you'd get in a live session. If a message scores badly here, it's definitely bad. If it scores well, double-check it with the script below.

## Who to test with

- **Six people per round** who've reported something to a city or a landlord before. Not classmates from the same course, and nobody who's seen the project.
- **15 minutes each**, in person or on a call with screen sharing.
- **Open with:** "I'm testing the wording, not you. There are no wrong answers, and you can stop any time."
- **Use a code like P03 in your notes, never a name.** Ask before recording, and delete recordings once the notes are done. If it's for a course, check your school's rules on research involving people.

## Script for a live session

For each scenario, show the resident copy for 20 seconds, then hide it.

1. "What happened to this request?"
2. "What would you do next, if anything?"
3. "How sure are you: very, somewhat, or not?"
4. After the last one: "Was there a word you'd change?"

Don't explain anything, and try not to react.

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
| People also understand plain *Cancelled* | The problem might be smaller than I thought. Say so, and [rethink](README.md#where-it-fits) |

Six people are enough to find the big problems, but not enough to prove a percentage.

---

Previous: [Roadmap](roadmap.md) &nbsp;|&nbsp; Next: [Wording review](wording-review.md)
