[Docs](../README.md) / [Product](README.md) / **Roadmap**

# Roadmap

## What got picked, and why

I scored these with RICE: reach x impact x confidence / effort. Reach only counts requests that involve *our* user, meaning someone whose request closed or stalled without a clear answer.

| Idea | Reach | Impact | Confidence | Effort (weeks) | Score | Decision |
|---|---|---|---|---|---|---|
| Reason and next step for every closing | 51,669 | 3 | 80% | 3 | 41,335 | Built |
| Same number when a request moves | 40,022 * | 2 | 30% | 2 | 12,007 | Built |
| Join duplicate reports | 50,027 * | 2 | 30% | 3 | 10,005 | Built |
| Email and text messages | 51,669 | 1 | 50% | 3 | 8,612 | Deferred |
| Expected date, and a warning when it passes | 38,863 | 2 | 50% | 5 | 7,773 | Next |
| Another status tracker | 58,586 | 0.25 | 50% | 4 | 1,831 | Stopped |

The real numbers come from Toronto's 2025 file: 51,669 cancelled, 38,863 still open, 58,586 cancelled or unknown. **The \* ones are guesses:** 8% and 10% of all requests, since nobody publishes those figures. That's why their confidence is only 30%.

RICE wasn't the only thing that decided it. If those guesses are too high, the two starred rows would drop down the list. I built them anyway because the City's own report mentions both problems, and a good closing reason doesn't help much if the request got lost along the way.

## Releases

| Release | What it proves | Done when |
|---|---|---|
| **1.0** (20 December 2026) | The idea works from start to end, with simulated systems | Done |
| **1.1 Wording** | Real people understand the answers | Two rounds with 6 people each. 5 of 6 understand each scenario |
| **1.2 Real systems** | The design survives contact with real products | Both developer accounts connected. All five scenarios run. Differences from the simulators written down |
| **1.3 Cloud** | Someone other than me can run it | Deployed, one drill done in Azure, restored from a backup by following the runbook |
| **2.0 Expected dates** | Waiting is as clear as closing | Story 6. Only if round two shows that people want it |

1.1 is first because it's cheap, and the results could change everything after it.

## Maybe later

- **Delays with a date**, from [change request 01](../business/change-request-01.md).
- **Splitting two reports** that were linked by mistake. Worth building the first time it comes up in testing.
- **Entra ID sign-in**, before any real staff use it.
- **French and other languages.** All the wording is in one file and one table, so it's doable. It really needs a translator, not a tool.

## Stopped

- **Another tracker.** The City already has one, and so does SolveTO.
- **Predicting how long a request will take.** The public file doesn't have a closing date, so there's nothing to train on.
- **A chatbot.** It would just have to make up the reason that nobody recorded.

---

Previous: [User stories](user-stories.md) &nbsp;|&nbsp; Next: [Wording test](wording-test.md)
