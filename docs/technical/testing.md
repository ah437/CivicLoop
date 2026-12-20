# Testing

130 tests, run on every change by [GitHub Actions](https://github.com/ah437/CivicLoop/actions). They use a real PostgreSQL, real HTTP between the parts, and a real browser. 91% of the code runs during the tests. Figures here are from 20 December 2026.

| Kind | What it covers | File |
|---|---|---|
| Rules | Each row of the decision tables | [`test_rules.py`](../../tests/test_rules.py) |
| Requests | Rules through the API and the database, including attempts to break them in SQL | [`test_requests.py`](../../tests/test_requests.py) |
| Integration | Whole journeys, lost replies, outages, renamed fields, recovery | [`test_integration.py`](../../tests/test_integration.py) |
| Failure | The main promise, below | [`test_failure.py`](../../tests/test_failure.py) |
| Security | Every refusal | [`test_security.py`](../../tests/test_security.py) |
| Website | A visitor, a phone, an operator, and the saved copy | [`test_website.py`](../../tests/test_website.py) |
| Reporting, wording, commands, data files | What their names say | [`tests`](../../tests) |

A second job starts the project exactly as the README says, on a machine that has never seen it. It runs a demonstration, sends load, backs up, deletes the database and restores it.

## The main promise

*No update lost, and no work order created twice.*

2,000 invented requests go through the real service. A fifth of incoming messages arrive twice, and they arrive out of order. On the way out, 3 in 10 calls fail, and half of those fail **after** the other system saved the work, which is the hard case.

| Run | Messages in | Calls out | This service: wrong, extra orders | Simple design: wrong, extra orders |
|---|---|---|---|---|
| 311 | 6,919 | 17,544 | 0, 0 | 419, 403 |
| 1 | 6,864 | 17,164 | 0, 0 | 438, 365 |
| 2 | 6,823 | 17,274 | 0, 0 | 452, 393 |

The simple design applies whatever arrives and sends again after any error. It is what most first versions do. Each run also left 20 to 30 messages stopped after six failures in a row. They all arrived when sent again, as an operator would do.

**What this does not show.** 30% is far worse than real life, where failures come in bursts. The requests are invented, so the mix of cases is too.

## Load

| Rate | Where | Updates | Within 60 s | 95% within | Slowest |
|---|---|---|---|---|---|
| 120 reports a minute, 4 minutes | Development machine, 2 cores | 2,712 | 100% | 0.24 s | 16.8 s |
| 60 a minute, 6 minutes, outside systems failing at random | Development machine | 2,010 | 99.0% | 1.09 s | 70.2 s |
| 40 a minute, 2 minutes | GitHub, in containers | 464 | 100% | 0.23 s | 14.1 s |

The target is 95% within 60 seconds at 20 reports a minute. One report in 20 arrives while ServiceNow is down, which explains the slowest ones. In the second row, 6 messages stopped because a field was "renamed", and 13 waited behind them. Both count as late. The simulators answer in milliseconds, and real products will not.

## Accessibility

All four pages were checked once with axe-core, with no problems found. Automatic tools find only some problems. Nobody has tried the site with a screen reader yet.

## Run them yourself

```bash
pip install -e '.[dev]' && playwright install chromium
docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres postgres:16-alpine
pytest -m "not slow"       # about 35 seconds
pytest                     # everything, about 3 minutes
```
