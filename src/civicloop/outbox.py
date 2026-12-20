"""Sends queued messages. Several workers can run at once without sending out of order."""

import random
import time
from collections.abc import Mapping
from typing import Any, Protocol

from psycopg_pool import ConnectionPool

from . import log, service
from .clients import CallResult, DeliveryError
from .config import Settings
from .db import transaction
from .rules import retry_delay

logger = log.get("civicloop.outbox")


class Target(Protocol):
    def deliver(self, operation: str, payload: dict[str, Any]) -> CallResult: ...


# The oldest unsent message of each stream goes first. A parked message holds its
# stream, because sending a newer state and then replaying an old one would undo it.
_CLAIM = """
SELECT o.*, (SELECT r.demo_run IS NOT NULL FROM core.request r WHERE r.id = o.request_id) AS is_demo
FROM msg.outbox o
WHERE o.state = 'PENDING' AND o.next_attempt_at <= now()
  AND NOT EXISTS (SELECT 1 FROM msg.outbox e WHERE e.stream_key = o.stream_key AND e.id < o.id
                    AND e.state IN ('PENDING', 'PARKED'))
ORDER BY o.next_attempt_at, o.id
LIMIT 1 FOR UPDATE OF o SKIP LOCKED
"""


def send_next(pool: ConnectionPool, targets: Mapping[str, Target], s: Settings) -> bool:
    """Send one message. Returns False when nothing is due.

    The row stays locked while the call runs. If this process dies, the lock goes
    and another worker sends the message again; every operation is safe to repeat.
    Demonstration runs go to the DEMO_ target when there is one, so connecting a real
    product never sends it invented visitors' requests.
    """
    with transaction(pool) as conn:
        conn.execute("SET LOCAL idle_in_transaction_session_timeout = '120s'")
        row: dict[str, Any] | None = conn.execute(_CLAIM).fetchone()  # type: ignore[assignment]
        if not row:
            return False
        attempt = row["attempts"] + 1
        token = log.trace_id.set(row["payload"].get("trace_id"))
        started, clock = time.time(), time.perf_counter()
        error: DeliveryError | None = None
        result: CallResult | None = None
        try:
            result = _target(targets, row).deliver(row["operation"], row["payload"])
        except DeliveryError as e:
            error = e
        except Exception as e:  # noqa: BLE001 - a bug must park one message, not stop the worker
            logger.exception("unexpected delivery failure")
            error = DeliveryError("BUG", f"{type(e).__name__}: {e}"[:300], retry=False)
        ms = round((time.perf_counter() - clock) * 1000)

        if result:
            state = "SENT"
            conn.execute("""UPDATE msg.outbox SET state = 'SENT', attempts = %s, sent_at = clock_timestamp(),
                last_error = NULL WHERE id = %s""", (attempt, row["id"]))
            if row["operation"] == "create_order" and result.external_id:
                service.order_confirmed(conn, row["payload"]["correlation_id"], result.external_id)
        else:
            assert error
            state = "RETRY" if error.retry and attempt < s.max_attempts else "PARKED"
            wait = max(retry_delay(attempt, s.retry_base_seconds, s.retry_cap_seconds, random.random()),
                       error.retry_after or 0)
            conn.execute("""UPDATE msg.outbox SET state = %s, attempts = %s, last_error = %s,
                next_attempt_at = clock_timestamp() + make_interval(secs => %s) WHERE id = %s""",
                         ("PARKED" if state == "PARKED" else "PENDING", attempt, f"{error.kind}: {error}", wait, row["id"]))
        conn.execute("""INSERT INTO msg.delivery_attempt
            (outbox_id, attempt_no, started_at, duration_ms, http_status, result, error_kind, error)
            VALUES (%s, %s, to_timestamp(%s), %s, %s, %s, %s, %s)""",
                     (row["id"], attempt, started, ms, result.http_status if result else error.http_status if error else None,
                      state, error.kind if error else None, str(error) if error else None))
        logger.log(30 if error else 20, "delivery attempt", extra={
            "outbox_id": row["id"], "target": row["target"], "operation": row["operation"], "attempt": attempt,
            "result": state, "error_kind": error.kind if error else None, "duration_ms": ms,
            "reference": row["payload"].get("reference")})
        log.trace_id.reset(token)
        return True


def _target(targets: Mapping[str, Target], row: dict[str, Any]) -> Target:
    demo = targets.get(f"DEMO_{row['target']}") if row["is_demo"] else None
    return demo or targets[row["target"]]


def replay(conn: Any, outbox_id: int, actor: str) -> bool:
    """Give a parked message a fresh set of attempts."""
    done = conn.execute("""UPDATE msg.outbox SET state = 'PENDING', attempts = 0, next_attempt_at = clock_timestamp()
        WHERE id = %s AND state = 'PARKED' RETURNING id""", (outbox_id,)).fetchone()
    if done:
        audit(conn, actor, "message.replayed", str(outbox_id))
    return bool(done)


def skip(conn: Any, outbox_id: int, reason: str, actor: str) -> bool:
    """Give up on a parked message, with a reason, so the ones behind it can go."""
    done = conn.execute("""UPDATE msg.outbox SET state = 'SKIPPED', last_error = %s
        WHERE id = %s AND state = 'PARKED' RETURNING id""", (f"Skipped: {reason}", outbox_id)).fetchone()
    if done:
        audit(conn, actor, "message.skipped", str(outbox_id), {"reason": reason})
    return bool(done)


def audit(conn: Any, actor: str, action: str, target: str | None = None, detail: dict | None = None) -> None:
    from psycopg.types.json import Jsonb
    conn.execute("INSERT INTO sec.audit (actor, action, target, detail) VALUES (%s, %s, %s, %s)",
                 (actor, action, target, Jsonb(detail or {})))
