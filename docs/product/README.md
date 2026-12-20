[Docs](../README.md) / **Product**

<img src="../images/section-product.svg" alt="Product" width="100%">

## Who it's for

**Someone whose 311 request was closed, and who has no idea what happened.**

Not every resident. If your pothole got filled, you're fine. The person who matters here reported a missed bin, waited, saw *Cancelled*, and now has to decide whether to report it all over again.

## The one question

> What happened to my request, and do I need to do anything?

A tracker answers a different question: *where is it?* Those already exist.

<img src="../images/problem.svg" alt="The public record compared with CivicLoop's answer" width="100%">

## Where it fits

| Alternative | Good at | What's missing |
|---|---|---|
| The City's tracker | Official status. The City plans clearer outcomes for every request [by the end of 2027](https://www.toronto.ca/legdocs/mmis/2026/cc/bgrd/backgroundfile-288660.pdf) | Until then, why a lot of requests closed |
| [SolveTO](https://solvecanada.ca/blog/toronto-311-plan-2027-i-shipped-it-in-february), an independent app | Reporting and tracking | The reason, because the City's data doesn't have it |
| Calling 311 | A human who can look into it | It takes time, every time |
| Reporting it again | Feels like progress | Might just become another duplicate |

So CivicLoop doesn't try to be a better tracker. It shows what it takes to *explain* an outcome, from the crew's choice of reason all the way to the resident's screen. An app on the outside can't do that, because the reason has to be captured at the moment the job closes.

**What would prove this wrong?** If people who only see *Cancelled* can already say what happened and what to do, there's no problem to solve. The [first round of testing](wording-test.md) checks exactly that.

## Product principles

1. **Say what happened first.** Everything else comes after.
2. **Always give a next step**, even if it's "you don't need to do anything".
3. **Never sound more certain than the record.** If the crew couldn't find it, say that. Don't say it was fixed.
4. **Ask crews for as little as possible.** One pick from a short list, and a note for one reason only.

## How we'd know it works

| | Metric | Target | Now |
|---|---|---|---|
| **North star** | People who can say what happened and what to do next | 5 of 6, per scenario | Not measured yet |
| **Guardrail** | People who are confident and wrong | 0 or 1 of 30 answers | Not measured yet |
| Quality | Requests closed with no reason | 0 | 0, enforced by the DB |
| Reliability | Updates delivered within 60 seconds | 95% | 99.0%, with faults switched on |
| Usage | Visitors who finish a demo they started | 7 in 10 | Counted, but no real visitors yet |

The guardrail matters more than it looks. Someone who's *unsure* calls 311 and finds out. Someone who's *wrongly sure* it was fixed stops looking. If new wording trades "unsure" for "confidently wrong", it made things worse.

And those are counts on purpose. "5 of 6" is honest. "83%" isn't, with six people.

---

Previous: [Power BI report](../operations/power-bi.md) &nbsp;|&nbsp; Next: [User stories](user-stories.md)
