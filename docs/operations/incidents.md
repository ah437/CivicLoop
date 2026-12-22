[Docs](../README.md) / [Operations](README.md) / **Incidents and drills**

# Incidents and drills

A couple of these broke by accident. Most I broke on purpose, to see how long it takes to notice and recover. All times are UTC, "noticed" means the software flagged it (not that a person read it), and everything ran on one machine against the simulators.

| # | What | Type | Noticed after | Fixed after |
|---|---|---|---|---|
| 1 | [Replaced work order stayed open](#1-replaced-work-order-stayed-open) | **Real bug** | 2 min 11 s | Same day |
| 2 | [Server lost, restored from backup](#2-server-lost-restored-from-backup) | Drill | Planned | 21 s |
| 3 | [Salesforce refuses sign-in](#3-salesforce-refuses-sign-in) | Drill | 1 s | 31 s |
| 4 | [ServiceNow stops answering](#4-servicenow-stops-answering) | Drill | 1 s | 69 s, by itself |
| 5 | [ServiceNow renames a field](#5-servicenow-renames-a-field) | Drill | 1 s | 31 s |
| 6 | [The first Azure deployment](#6-the-first-azure-deployment) | **Real** | At once | Same hour |
| 7 | [ServiceNow stops answering, in Azure](#7-servicenow-stops-answering-in-azure) | Drill | 1 s | 63 s, by itself |

Still to do: a drill that blocks web traffic on the Azure server.

## 1. Replaced work order stayed open

This was the most interesting one, because every test was passing at the time.

**What happened.** A request moved from Solid Waste to Toronto Water, and CivicLoop cancelled the old work order. Then the old crew hit *Start*, which reopened it on their side. CivicLoop correctly ignored that late event, but it didn't tell anyone. So now two crews had the same job.

**How it was found.** Reconciliation flagged `CL-2026-001004-1: fields differ` during a demo run.

**Root cause.** The rule covered what a late message does to *our* data, but not what it does to *theirs*.

**Fix.** If a replaced work order comes back to life, CivicLoop cancels it again. Covered by `test_old_team_is_told_again_when_it_keeps_working`.

**Takeaway.** Ignoring a late message isn't enough on its own. The other system now has a different idea of what's going on, and you need to deal with that too.

## 2. Server lost, restored from backup

**Drill.** Take a backup, delete every container and the DB volume, then restore. This runs in CI on every push.

**Result.** 91 requests before, 91 after, back up in 21 seconds. The target is 60 minutes, but that would include building a new server, which this drill doesn't do.

**Found along the way.** Postgres roles belong to the *server*, not the DB, so they aren't included in the dump, and restoring onto a new server fails without them. The restore script now creates them first.

## 3. Salesforce refuses sign-in

**Drill.** Salesforce rejects our token for 20 seconds.

**Result.** CivicLoop fetched a new token, got refused again, and parked the message after one try. Once access was back, *Send again* delivered it and the request closed normally.

**Why not keep retrying?** A bad secret won't fix itself, and spamming the login could lock the integration account.

## 4. ServiceNow stops answering

**Drill.** Every call to ServiceNow returns a 503 for 45 seconds.

**Result.** Nobody had to do anything. The message kept retrying with longer and longer gaps, got through once ServiceNow was back, and the request closed 69 seconds after the outage started.

## 5. ServiceNow renames a field

**Drill.** `correlation_id` disappears for 20 seconds.

**Result.** Parked after one try, with an error that tells you what to look at: *ServiceNow ignored the correlation_id filter; check the table's fields*. After the fix, *Send again* delivered it.

**Why it matters.** ServiceNow doesn't return an error here. It just skips the unknown filter and returns whatever work order it finds. A client that trusted that would have attached the request to someone else's job.

## 6. The first Azure deployment

**What happened.** All 14 resources were created in 9 minutes. After that, setting up the server failed twice and a drill failed once.

| Problem | Why nothing caught it before | Fix |
|---|---|---|
| Four services built the same image at the same time. Docker on Ubuntu 24.04 refuses that | CI runs a newer Docker, which allows it | Only `setup` builds now |
| Certificate renewal would have failed after 90 days, because Nginx holds port 80 | It wouldn't show up until three months in | Renewals go through Nginx |
| The drill got logged out without any error | Cookies are HTTPS-only in Azure, and the drill used plain HTTP inside Docker | The drill stops at the first refusal, and uses the HTTPS address |
| The student subscription only allows 5 regions, none in Canada | The policy is set by the university | North Central US |

**What changed.** [`azure_up.sh`](../../scripts/azure_up.sh) does the whole thing in one command, without SSH, and checks the result from outside.

## 7. ServiceNow stops answering, in Azure

Same as drill 4, but on the real deployment with the managed database. It was noticed after 1 second, retried with backoff, and the request closed normally 63 seconds after the fault started. Nobody had to touch it. Taking a backup and restoring it into a scratch database took 2 seconds.

## Practice: an index disappears

I dropped both indexes on the message queue with 220,000 rows in the table. The worker's query went from 2.6 ms to about 18 ms. That's slower, but not enough for anyone to notice, so watching response times alone wouldn't have caught it.

The more useful find was actually in the *healthy* query plan. It was reading all 20,000 waiting messages every time because of `clock_timestamp()`. Switching to `now()` brought it down to 0.03 ms. [The details are here](../architecture/database.md#tuning-the-hottest-query).

## Other bugs worth remembering

| Bug | Found by | Why it mattered |
|---|---|---|
| `disable-operator` printed success, then rolled back its own change. `replay` had the same bug | Writing a test for the command | Someone who'd left would still have had access |
| `assignment_group` was sent by name, without the flag ServiceNow needs for names | Reading the Table API docs while writing the setup guide | Work orders would have had no team |
| The first ServiceNow client trusted whatever row a search returned | Reading how the product treats unknown filters | See drill 5 |
| The worker container had no health check, so `docker compose up --wait` failed | The first CI run on a clean machine | Setup would have failed for anyone else trying it |

## Template for the next one

> **What happened** (what people saw)<br>
> **How it was found**<br>
> **Timeline** (started, noticed, fixed)<br>
> **Root cause** (keep asking why until you reach something you can change)<br>
> **Fix**<br>
> **How we'd catch it sooner**<br>
> **Takeaway**

---

Previous: [Operations](README.md) &nbsp;|&nbsp; Next: [Security](security.md)
