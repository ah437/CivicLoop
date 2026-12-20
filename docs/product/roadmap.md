# Roadmap

## Choosing what to build

Scored with RICE: reach × impact × confidence ÷ effort. Reach counts requests in a year that involve **our user**, someone whose request closed or stalled without a clear answer.

| Idea | Reach | Impact | Confidence | Effort (weeks) | Score | Decision |
|---|---|---|---|---|---|---|
| Reason and next step for every closing | 51,669 | 3 | 80% | 3 | 41,335 | Built |
| Same number when a request moves | 40,022 * | 2 | 30% | 2 | 12,007 | Built |
| Join duplicate reports | 50,027 * | 2 | 30% | 3 | 10,005 | Built |
| Email and text messages | 51,669 | 1 | 50% | 3 | 8,612 | Deferred |
| Expected date, and a warning when it passes | 38,863 | 2 | 50% | 5 | 7,773 | Next |
| Another status tracker | 58,586 | 0.25 | 50% | 4 | 1,831 | Stopped |

Real counts come from Toronto's 2025 file: 51,669 cancelled, 38,863 still open, and 58,586 cancelled or unknown. **\* Assumed** 8% and 10% of 500,269, because nobody publishes these. That is why confidence is 30%.

**The scores are not the decision.** The two starred rows would rank lower if the guesses are high. They were built anyway, because the City's own report names both problems, and because closing with a reason does not work if the request has been lost on the way.

## Releases

| Release | What it proves | Leave it when |
|---|---|---|
| **1.0** (20 December 2026) | The idea works from start to end, with simulated systems | Done |
| **1.1 Wording** | Real people understand the answers | Two rounds with 6 people each. 5 of 6 understand each scenario |
| **1.2 Real systems** | The design survives contact with real products | Both developer accounts connected. All five scenarios run. Differences from the simulators written down |
| **1.3 Cloud** | Someone other than the author can run it | Deployed, one drill done in Azure, restored from a backup by following the runbook |
| **2.0 Expected dates** | Waiting is as clear as closing | Story 6. Only if round two shows that people want it |

Order matters. 1.1 comes first because it is cheap and could change everything after it.

## Later, if there is a reason

- **Delays with a date**, from [change request 01](../business/change-request-01.md).
- **Separate two reports** that were joined by mistake. Build it the first time it happens in testing.
- **Microsoft Entra sign-in**, before any real staff use it.
- **French, and other languages.** Wording is in one file and one table, which helps. It needs a translator, not a tool.

## Stopped

- **Another tracker.** The City has one, and so does SolveTO.
- **Predicting how long a request will take.** The public file has no closing date, so there is nothing to learn from.
- **A chatbot.** It would have to make up the reason that nobody recorded.
