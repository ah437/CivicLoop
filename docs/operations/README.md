[Docs](../README.md) / **Operations**

<img src="../images/section-operations.svg" alt="Operations" width="100%">

This is the runbook. If something's wrong with CivicLoop, start here.

<img src="../images/screen-operations.png" alt="The operations console, with one stopped message" width="100%">

The console at `/operations.html` is laid out in the order you'd probably check things: is anything stuck, is a system down, are updates late, and do both sides agree?

## The first five minutes

1. **Open the console.** If it doesn't load, jump to [The site is down](#the-site-is-down).
2. **Check "Stopped, need you".** Each stuck message shows its reason.
3. **Open one of the affected requests.** The pink copy has every message and every failed try, with timestamps.
4. **Fix the cause first.** If you replay a message without fixing anything, it'll just get parked again.
5. **Write down times as you go:** when you noticed, what you saw, what you did. You'll need it for the [incident write-up](incidents.md).

## What the error means

| Error | Likely cause | Fix |
|---|---|---|
| `SIGN_IN` | The secret changed, expired, or the integration user was switched off | Set the new secret in `.env`, run `docker compose up -d`, then **Send again** |
| `REFUSED` with `INVALID_FIELD` | Someone renamed or removed a Salesforce field | Restore the field, or change the [client](../../src/civicloop/clients/salesforce.py) and release. Then **Send again** |
| `CONTRACT` | ServiceNow no longer knows `correlation_id` | Restore the field, then **Send again**. Also look for an order with an empty `correlation_id` from the same minute and close it, because a crew could pick it up |
| `NOT_FOUND` | The order was deleted in ServiceNow | Check with the team. If it's really gone, **Skip** with a reason |
| `UNAVAILABLE`, `TIMEOUT`, `NETWORK`, `BUSY` | The other system was down for longer than our six tries | Check that it's back up, then **Send again** |
| `BUG` | A bug on our side | Find the trace ID in the logs and report it. Don't skip it |

> [!WARNING]
> **Skip** means the message is never sent. Only use it when a newer message already covers everything the old one said.

## The site is down

```bash
docker compose ps                       # is everything "Up" and "healthy"?
curl -i localhost:8080/healthz          # does the API answer?
curl -i localhost:8080/readyz           # can it reach the database and a worker?
docker compose logs --tail 50 web api worker
```

| You see | Likely cause | Do this |
|---|---|---|
| No answer from outside, but `localhost` works | Firewall, network security group or DNS | Check ports 80 and 443 in Azure and with `sudo ufw status` |
| 502 from Nginx | The API isn't running | `docker compose up -d api`, then read its log |
| `database_unavailable` | The DB is down or the password is wrong | `docker compose logs db`. In Azure, check that the server is started |
| `worker_missing` | The worker stopped | `docker compose restart worker`, then read its log |
| Certificate warning | The cert wasn't renewed | `sudo certbot renew`, then `docker compose restart web` |

## Updates are slow, but nothing's stuck

1. Look at **Waiting to be sent**. If that number keeps growing, the worker can't keep up.
2. Check **Answered in** for each system. If ServiceNow takes 4 seconds a call, three senders max out at 45 calls a minute.
3. Increase `WORKER_THREADS` or start a second worker. Either way, messages stay in order.
4. If the DB is what's slow, make sure the indexes are there. `\di msg.*` should list `outbox_due` and `outbox_blocked`.

## The two systems disagree

The console lists each key and what's different. Open the request, compare it with the other system, and find the last message about it. `missing there` usually means someone deleted a record, and `fields differ` usually means someone edited one by hand.

To run the comparison again right away: `docker compose exec worker civicloop reconcile`

## Backup and restore

```bash
./scripts/backup.sh                                  # dump, verify it's readable, keep the last 14
./scripts/restore.sh backups/civicloop_<time>.dump   # replace the DB and start everything again
```

Anything that came in after the backup is lost from CivicLoop, but it still exists in the other two systems. Run a comparison after restoring and use that list to find what's missing.

## Routine jobs

| How often | What |
|---|---|
| Daily, automatic | Backup at 07:15 UTC. [`watch.sh`](../../scripts/watch.sh) checks health every 5 minutes |
| Weekly | Skim the Operations page of the [Power BI report](power-bi.md) for anything getting slowly worse |
| Monthly | Run [`access-review.ps1`](../../scripts/access-review.ps1), restore the latest backup on a laptop, run a [drill](../../scripts/drill.py), update the dependencies |

## Managing access

```bash
docker compose run --rm setup civicloop create-operator sam --role viewer
docker compose run --rm setup civicloop disable-operator sam     # takes effect on their next click
docker compose run --rm setup civicloop create-client partner --scope requests:read
```

---

Previous: [Simulators](../integrations/simulators.md) &nbsp;|&nbsp; Next: [Incidents and drills](incidents.md)
