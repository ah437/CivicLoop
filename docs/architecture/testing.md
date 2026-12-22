[Docs](../README.md) / [Architecture](README.md) / **Testing**

# Testing

147 tests, run on every push by [GitHub Actions](https://github.com/ah437/CivicLoop/actions). They run against a real PostgreSQL DB, real HTTP between the parts and a real browser, so there's very little mocking. Coverage is at 91%.

| Suite | What it checks | File |
|---|---|---|
| Rules | Every row of the decision tables | [`test_rules.py`](../../tests/test_rules.py) |
| Requests | The rules through the API and DB, plus attempts to break them in raw SQL | [`test_requests.py`](../../tests/test_requests.py) |
| Integration | Full journeys, lost replies, outages, renamed fields, recovery | [`test_integration.py`](../../tests/test_integration.py) |
| Failure | 2,000 requests through a very bad network | [`test_failure.py`](../../tests/test_failure.py) |
| Security | Every way a request should get refused | [`test_security.py`](../../tests/test_security.py) |
| UI | A visitor, a phone, an operator, and the offline copy of the site | [`test_website.py`](../../tests/test_website.py) |
| ServiceNow scripts | The two real scripts, run in Node on stand-ins for ServiceNow's objects, with the API receiving what they send | [`test_servicenow_scripts.py`](../../tests/test_servicenow_scripts.py) |
| Everything else | Reporting views, resident wording, CLI commands, data files | [`tests/`](../../tests) |

A second CI job spins up the whole stack in containers on a clean machine, following the README steps. It runs a demo, puts it under load, takes a backup, deletes the DB volume and then restores it.

## The failure test

What I wanted to prove: **no update gets lost, and no work order gets created twice.**

2,000 made-up requests go through the real service. On the way in, a fifth of the events arrive twice and the order gets shuffled. On the way out, 30% of calls fail, and half of those fail *after* the other system already saved the work. That last case is what trips up most retry logic, because if you just retry you end up with a duplicate.

<img src="../../web/assets/results.svg" alt="Requests in the wrong state: 419, 438 and 452 for the simple design, 0 for CivicLoop" width="100%">

| Run (random seed) | Events in | Calls out | CivicLoop: wrong / extra orders | Simple design: wrong / extra orders |
|---|---|---|---|---|
| 311 | 6,919 | 17,544 | 0 / 0 | 419 / 403 |
| 1 | 6,864 | 17,164 | 0 / 0 | 438 / 365 |
| 2 | 6,823 | 17,274 | 0 / 0 | 452 / 393 |

The "simple design" applies whatever arrives and retries after any error, which is roughly what a first version usually looks like.

Each run also left 20 to 30 messages parked after six failures in a row. The test replays them like an operator would, and they all go through.

A couple of caveats: a 30% failure rate is way worse than real life, where failures tend to come in bursts. And since the requests are made up, the mix of cases is made up too.

## Load

| Load | Where | Updates | Within 60 s | p95 | Slowest |
|---|---|---|---|---|---|
| 120 reports/min for 4 min | Dev machine, 2 cores | 2,712 | 100% | 0.24 s | 16.8 s |
| 60 reports/min for 6 min, with random faults | Dev machine | 2,010 | 99.0% | 1.09 s | 70.2 s |
| 40 reports/min for 2 min | GitHub runner, in containers | 464 | 100% | 0.23 s | 14.1 s |

The target is 95% within 60 seconds at 20 reports a minute. One report in 20 is set up to hit an outage on purpose, and that's where the slowest ones come from. In the second row, six messages got parked because a field was "renamed" and 13 were queued behind them. All of those count as late.

Keep in mind the simulators reply in milliseconds. The real products won't be that fast.

## Accessibility

All five pages pass axe-core with zero violations. That only catches some issues though, and nobody's gone through the site with a screen reader yet.

## Running the tests

```bash
pip install -e '.[dev]' && playwright install chromium
docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres postgres:16-alpine

pytest -m "not slow"     # about 35 seconds
pytest                   # everything, about 3 minutes
```

---

Previous: [Technical decisions](decisions.md) &nbsp;|&nbsp; Next: [Integrations](../integrations/README.md)
