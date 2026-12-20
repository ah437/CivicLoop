"""Compare our records with both systems and report what does not match.

A difference is "in flight" when a message about it is still waiting to be sent.
Anything else is a fault somebody must look at.
"""

from typing import Any

from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from . import log
from .clients import OAuthClient
from .db import transaction

logger = log.get("civicloop.reconcile")


def compare(ours: dict[str, dict], theirs: dict[str, dict], waiting: set[str]) -> dict[str, Any]:
    """Pure comparison. Both sides map a key to the fields that must agree."""
    differences, in_flight, matched = [], 0, 0
    for key in sorted(ours.keys() | theirs.keys()):
        a, b = ours.get(key), theirs.get(key)
        if a == b:
            matched += 1
        elif key in waiting:
            in_flight += 1
        else:
            problem = "missing there" if b is None else "unknown here" if a is None else "fields differ"
            differences.append({"key": key, "problem": problem, "ours": a, "theirs": b})
    return {"ours": len(ours), "theirs": len(theirs), "matched": matched, "in_flight": in_flight,
            "differences": differences}


def run(pool: ConnectionPool, clients: dict[str, OAuthClient]) -> dict[str, dict]:
    # Read the outside systems first: a change made after that shows up as in flight or
    # recent, not as a fault.
    crm_side, work_side = ({key: row for name, client in clients.items() if name.endswith(system)
                            for key, row in client.snapshot().items()} for system in ("CRM", "WORK"))
    results = {}
    with transaction(pool) as conn:
        waiting = {r["stream_key"] for r in conn.execute(  # type: ignore[call-overload]
            """SELECT DISTINCT stream_key FROM msg.outbox WHERE state IN ('PENDING', 'PARKED')
               OR sent_at > now() - interval '2 minutes'""")}
        ours_crm = {r["reference"]: {"status": r["status"], "outcome": r["outcome_code"], "division": r["division"]}  # type: ignore[call-overload]
                    for r in conn.execute("""SELECT r.reference, x.external_value AS status, r.outcome_code, d.name AS division
                        FROM core.request r JOIN ref.division d ON d.code = r.division
                        JOIN ref.external_status x ON x.system = 'CRM' AND x.status = r.status""")}
        # An order we replaced or cancelled is state 4 there; a finished one is 3 or 4.
        ours_work = {r["correlation_id"]: {"open": r["status"] == "OPEN", "copies": 1}  # type: ignore[call-overload]
                     for r in conn.execute("SELECT correlation_id, status FROM core.work_order")}
        theirs_work = {k: {"open": v["state"] in ("1", "2"), "copies": v["copies"]} for k, v in work_side.items()}
        for system, a, b, prefix in (("CRM", ours_crm, crm_side, "CRM:"), ("WORK", ours_work, theirs_work, "WORK:")):
            r = compare(a, b, {w.removeprefix(prefix) for w in waiting if w.startswith(prefix)})
            conn.execute("""INSERT INTO msg.reconciliation (system, ours, theirs, matched, in_flight, differences)
                VALUES (%s, %s, %s, %s, %s, %s)""",
                         (system, r["ours"], r["theirs"], r["matched"], r["in_flight"], Jsonb(r["differences"])))
            logger.log(40 if r["differences"] else 20, "reconciled", extra={
                "system": system, "matched": r["matched"], "in_flight": r["in_flight"], "faults": len(r["differences"])})
            results[system] = r
    return results
