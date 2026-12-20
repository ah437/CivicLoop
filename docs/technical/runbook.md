# Runbook

For whoever is looking after the service. Start with the operations page (`/operations.html`). It answers four questions in order: is anything stopped, is a system down, are updates late, do the systems agree?

## First five minutes

1. **Open the operations page.** If it does not load, go to [The site does not answer](#the-site-does-not-answer).
2. **Look at *Stopped, need you*.** The reason is next to each message.
3. **Open one affected request.** The pink copy shows every message and every failed try, with times.
4. **Decide:** is the cause fixed? If not, fix it first. Sending again without a fix just stops again.
5. **Write down** the time you noticed, what you saw and what you did. You will need it for the [incident record](incidents.md).

## What the reasons mean

| Reason starts with | Likely cause | Do this |
|---|---|---|
| `SIGN_IN` | The secret changed, expired, or the integration user was switched off | Set the new secret in `.env`, run `docker compose up -d`, then **Send again** |
| `REFUSED` with `INVALID_FIELD` | Someone renamed or removed a Salesforce field | Restore the field, or change the [client](../../src/civicloop/clients/salesforce.py) and release. Then **Send again** |
| `CONTRACT` | ServiceNow no longer knows `correlation_id` | Restore the field, then **Send again**. Also look for an order with an empty `correlation_id` from the same minute and close it, because a crew could pick it up |
| `NOT_FOUND` | The order was deleted in ServiceNow | Check with the team. If it is really gone, **Skip** with a reason |
| `UNAVAILABLE`, `TIMEOUT`, `NETWORK`, `BUSY` | The other system was down longer than our six tries | Check that it is back, then **Send again** |
| `BUG` | Our mistake | Find the trace number in the logs. Do not skip. Report it |

**Skip** means the message is never sent. Use it only when a newer message says everything the old one did.

## The site does not answer

```bash
docker compose ps                       # is everything "Up" and "healthy"?
curl -i localhost:8080/healthz          # does the API answer?
curl -i localhost:8080/readyz           # can it reach the database and a worker?
docker compose logs --tail 50 web api worker
```

| You see | Likely cause | Do this |
|---|---|---|
| No answer from outside, but `localhost` works | Firewall, network security group or DNS | Check ports 80 and 443 in Azure and with `sudo ufw status` |
| 502 from Nginx | The API is not running | `docker compose up -d api`, then read its log |
| `database_unavailable` | Database is down or the password is wrong | `docker compose logs db`. In Azure, check that the server is started |
| `worker_missing` | The worker stopped | `docker compose restart worker`, then read its log |
| Certificate warning | It was not renewed | `sudo certbot renew`, then `docker compose restart web` |

## Updates are late but nothing is stopped

1. Look at *Waiting to be sent*. A number that keeps growing means the worker cannot keep up.
2. Check *Answered in* for each system. If ServiceNow takes 4 seconds, three senders can only do 45 calls a minute.
3. Raise `WORKER_THREADS`, or run a second worker. Order is kept either way.
4. If the database is slow, check that the indexes are there: `\di msg.*` should list `outbox_due` and `outbox_blocked`.

## The systems do not agree

The page lists each key and what differs. Open the request, compare it with the other system, and find the last message about it. **`missing there`** usually means someone deleted a record. **`fields differ`** usually means someone edited it by hand. Compare again with `docker compose exec worker civicloop reconcile`.

## Back up and restore

```bash
./scripts/backup.sh                                  # saves, checks the file can be read, keeps 14
./scripts/restore.sh backups/civicloop_<time>.dump   # replaces the database and starts everything
```

Requests made after the backup are gone from CivicLoop but not from the other systems. Run the comparison after a restore, and use its list to find them.

## Regular work

| When | What |
|---|---|
| Every day (automatic) | Backup at 07:15 UTC. `scripts/watch.sh` checks every 5 minutes |
| Every week | Read the operations page of the Power BI report. Is anything slowly getting worse? |
| Every month | `access-review.ps1`. Restore the newest backup on a laptop. Run one [drill](../../scripts/drill.py). Update the packages in `requirements.lock` |

## People

```bash
docker compose run --rm setup civicloop create-operator sam --role viewer
docker compose run --rm setup civicloop disable-operator sam     # works on their next click
docker compose run --rm setup civicloop create-client partner --scope requests:read
```
