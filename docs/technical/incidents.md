# Incidents, drills and defects

Drills break something on purpose and measure the repair. Defects are real mistakes found while building. Times are UTC, and *noticed* is when the service recorded the failure, not when a person read it. The drills ran on a single machine against the simulators.

| # | What | Kind | Noticed | Repaired |
|---|---|---|---|---|
| 1 | Replaced work order stayed open | Real defect | 2 min 11 s | Same day |
| 2 | Server lost, restored from backup | Drill | Planned | 21 s |
| 3 | Salesforce refuses sign-in | Drill | 1 s | 31 s |
| 4 | ServiceNow stops answering | Drill | 1 s | 69 s, without help |
| 5 | ServiceNow renames a field | Drill | 1 s | 31 s |

Not done yet: **blocked web traffic in Azure**, because it needs a deployed server.

## 1. Replaced work order stayed open

**What happened.** During a demonstration run, a request moved from Solid Waste to Water. The service cancelled the old work order. Then the old team pressed *Start*, which opened it again. CivicLoop correctly ignored that late message, but told nobody. Two teams now had the job.

**How it was found.** The comparison of records reported `CL-2026-001004-1: fields differ`. Every test had passed.

**Cause.** The rule covered what a late message does to *our* records. Nobody had asked what it does to *theirs*.

**Fix.** When a replaced order becomes active again, the service cancels it again. Test: `test_old_team_is_told_again_when_it_keeps_working`.

**Lesson.** "Ignore it" is a decision about one system. Ask what the other system now believes.

## 2. Server lost, restored from backup

**Drill.** Back up, delete every container and the database volume, then restore. Part of every build.

**Result.** 91 requests before, 91 after, running again in 21 seconds. The target is 60 minutes, so most of that hour would go to creating a new server, which this drill does not include.

**Found while preparing.** Access groups belong to the database *server*, not the database. A backup does not contain them, and a restore onto a new server fails without them. The restore script creates them first.

## 3. Salesforce refuses sign-in

**Drill.** Salesforce rejects our token for 20 seconds.

**Result.** The service got a new token, was refused again, and stopped the message after one try. After the repair, *Send again* delivered it, and the request closed normally.

**Why not keep trying?** A wrong secret does not fix itself, and repeated failures can lock the integration account.

## 4. ServiceNow stops answering

**Drill.** Every call to ServiceNow fails with 503 for 45 seconds.

**Result.** Nobody had to do anything. The message was tried again with longer and longer waits, arrived after ServiceNow came back, and the request closed 69 seconds after the outage began.

## 5. ServiceNow renames a field

**Drill.** `correlation_id` no longer exists for 20 seconds.

**Result.** Stopped after one try: *ServiceNow ignored the correlation_id filter; check the table's fields*. After the repair, *Send again* delivered it.

**Why this one matters.** ServiceNow gives no error here. It ignores the unknown filter and returns any order. A client that trusted the answer would have attached this request to someone else's work order.

## Practice: an index disappears

Both indexes on the message queue were removed with 220,000 messages in the table. The query went from 2.6 ms to about 18 ms. That is slower, but nobody would have noticed, so watching response times alone would not catch it.

The useful find was in the healthy plan: it was reading all 20,000 waiting messages each time, because the query compared dates with `clock_timestamp()`. Changing that to `now()` took it to 0.03 ms. [Details](database.md#making-the-busiest-query-fast).

## Other defects

| # | Defect | Found by | Why it mattered |
|---|---|---|---|
| 2 | `disable-operator` said it had worked and then undid its own change. `replay` did the same | A test written for the command | Someone who left would have kept their access |
| 3 | `assignment_group` was sent by name without the setting ServiceNow needs for names | Reading the Table API rules while writing the setup steps | Orders would have had no team |
| 4 | The first ServiceNow client trusted the row it got back from a search | Reading how the product treats unknown filters | See drill 5 |
| 5 | The health check for the worker was missing, so `docker compose up --wait` failed | The first build on a clean machine | The setup instructions would have failed for other people |

## Template

Copy this for the next one:

> **What happened** (what people saw) · **How it was found** · **Timeline** (started, noticed, repaired) · **Cause** (keep asking why until the answer is something you can change) · **Fix** · **How we will notice sooner** · **Lesson**
