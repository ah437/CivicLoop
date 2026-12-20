"""Applies messages to requests. Each public function runs in one transaction.

Why one transaction: the inbox row, the request, its history and the messages
going out are saved together or not at all. That is the outbox pattern.
"""

import json
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from . import log
from .errors import Problem, refused
from .rules import Action, OrderState, Outcome, WorkEvent, WorkMessage, decide_withdrawal, decide_work

logger = log.get("civicloop.service")
Row = dict[str, Any]


@dataclass(frozen=True)
class Receipt:
    """What we tell the sender. Repeats get the same answer as the first message."""

    result: str
    detail: str
    reference: str | None
    repeat: bool = False

    def body(self) -> dict:
        return {"result": self.result, "detail": self.detail, "reference": self.reference, "repeat": self.repeat}


# --- inbox -------------------------------------------------------------------

def _seen_before(conn: psycopg.Connection, source: str, message_id: str) -> Receipt | None:
    """BR-08: hold the message number, then return the earlier answer if there is one."""
    conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"inbox:{source}:{message_id}",))
    # A refused message is checked again, because the sender or a setting may have been fixed.
    row = conn.execute("""UPDATE msg.inbox SET repeats = repeats + 1
        WHERE source = %s AND message_id = %s AND result <> 'REJECTED' RETURNING response""",
                       (source, message_id)).fetchone()
    if not row:
        return None
    r = row["response"]  # type: ignore[call-overload]
    return Receipt(r["result"], r["detail"], r["reference"], repeat=True)


def _file(conn: psycopg.Connection, source: str, message_id: str, kind: str, payload: dict,
          result: str, detail: str, request: Row | None) -> Receipt:
    receipt = Receipt(result, detail, request["reference"] if request else None)
    conn.execute("""INSERT INTO msg.inbox (source, message_id, kind, payload, result, reason, response, request_id)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (source, message_id) DO UPDATE SET payload = excluded.payload, result = excluded.result,
            reason = excluded.reason, response = excluded.response, request_id = excluded.request_id""",
                 (source, message_id, kind, Jsonb(payload), result, None if result == "APPLIED" else detail,
                  Jsonb(receipt.body()), request["id"] if request else None))
    logger.info("message handled", extra={"source": source, "message_id": message_id, "kind": kind,
                                          "result": result, "detail": detail, "reference": receipt.reference})
    return receipt


def file_rejection(conn: psycopg.Connection, source: str, message_id: str, kind: str, payload: dict,
                   problem: Problem, request_id: Any) -> None:
    """Keep a refused message so support can see what was sent and why it failed."""
    conn.execute("""INSERT INTO msg.inbox (source, message_id, kind, payload, result, reason, response, request_id)
        VALUES (%s, %s, %s, %s, 'REJECTED', %s, %s, %s)
        ON CONFLICT (source, message_id) DO UPDATE SET repeats = msg.inbox.repeats + 1
            WHERE msg.inbox.result = 'REJECTED'""",
                 (source, message_id, kind, Jsonb(payload), problem.detail, Jsonb(problem.body()), request_id))


# --- small helpers -------------------------------------------------------------

def _event(conn: psycopg.Connection, request: Row, kind: str, source: str, detail: str, *, applied: bool = True,
           to_status: str | None = None, to_division: str | None = None, message_id: str | None = None,
           occurred_at: datetime | None = None) -> None:
    conn.execute("""INSERT INTO core.event (request_id, kind, source, applied, from_status, to_status,
            from_division, to_division, detail, message_id, occurred_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, coalesce(%s, clock_timestamp()))""",
                 (request["id"], kind, source, applied, request["status"], to_status or request["status"],
                  request["division"], to_division or request["division"], detail, message_id, occurred_at))


def _send(conn: psycopg.Connection, request_id: Any, target: str, operation: str, stream: str, payload: dict) -> None:
    conn.execute("""INSERT INTO msg.outbox (request_id, target, operation, stream_key, payload)
        VALUES (%s, %s, %s, %s, %s)""", (request_id, target, operation, stream, Jsonb(payload)))


def _tell_crm(conn: psycopg.Connection, request_id: Any) -> None:
    """Queue the request's current state for the CRM. Sends the whole state, so a repeat is harmless."""
    r = conn.execute("""SELECT r.id, r.reference, r.crm_case_id, r.trace_id, x.external_value AS status,
            r.outcome_code, r.outcome_note, r.needs_review, d.name AS division, p.reference AS linked_to
        FROM core.request r JOIN ref.division d ON d.code = r.division
        JOIN ref.external_status x ON x.system = 'CRM' AND x.status = r.status
        LEFT JOIN core.request p ON p.id = r.duplicate_of WHERE r.id = %s""", (request_id,)).fetchone()
    assert r
    payload = {k: r[k] for k in ("reference", "crm_case_id", "trace_id", "status", "outcome_code",  # type: ignore[call-overload]
                                 "outcome_note", "needs_review", "division", "linked_to")}
    _send(conn, request_id, "CRM", "update_case", f"CRM:{payload['reference']}", payload)


def _open_order(conn: psycopg.Connection, request: Row, division: str, reason: str) -> None:
    row = conn.execute("SELECT coalesce(max(order_no), 0) + 1 AS n FROM core.work_order WHERE request_id = %s",
                       (request["id"],)).fetchone()
    n = row["n"]  # type: ignore[index,call-overload]
    correlation = f"{request['reference']}-{n}"
    conn.execute("""INSERT INTO core.work_order (request_id, order_no, division, correlation_id)
        VALUES (%s, %s, %s, %s)""", (request["id"], n, division, correlation))
    info = conn.execute("""SELECT d.assignment_group, t.name AS request_type FROM ref.division d, ref.request_type t
        WHERE d.code = %s AND t.code = %s""", (division, request["request_type"])).fetchone()
    assert info
    _send(conn, request["id"], "WORK", "create_order", f"WORK:{correlation}",
          {"correlation_id": correlation, "reference": request["reference"], "trace_id": request["trace_id"],
           "assignment_group": info["assignment_group"], "request_type": info["request_type"],  # type: ignore[call-overload]
           "location_key": request["location_key"], "reason": reason})


def _end_order(conn: psycopg.Connection, order: Row, status: str) -> None:
    conn.execute("UPDATE core.work_order SET status = %s, ended_at = now() WHERE id = %s", (status, order["id"]))


def _cancel_remote_order(conn: psycopg.Connection, request: Row, order: Row, reason: str) -> None:
    _send(conn, request["id"], "WORK", "cancel_order", f"WORK:{order['correlation_id']}",
          {"correlation_id": order["correlation_id"], "reference": request["reference"],
           "trace_id": request["trace_id"], "reason": reason})


def _close(conn: psycopg.Connection, request: Row, outcome: str, note: str | None) -> None:
    conn.execute("""UPDATE core.request SET status = 'CLOSED', outcome_code = %s, outcome_note = %s,
        closed_at = now(), needs_review = false WHERE id = %s""", (outcome, note, request["id"]))
    _tell_crm(conn, request["id"])
    # BR-05: linked reports close with the same outcome, so nobody is left waiting.
    for child in conn.execute("SELECT * FROM core.request WHERE duplicate_of = %s AND status <> 'CLOSED' FOR UPDATE",
                              (request["id"],)).fetchall():
        child_row: Row = child  # type: ignore[assignment]
        _event(conn, child_row, "linked.closed", "CIVICLOOP", f"Closed with {request['reference']}", to_status="CLOSED")
        conn.execute("""UPDATE core.request SET status = 'CLOSED', outcome_code = %s, outcome_note = %s,
            closed_at = now() WHERE id = %s""", (outcome, note, child_row["id"]))
        _tell_crm(conn, child_row["id"])


def _setting(conn: psycopg.Connection, name: str) -> int:
    row = conn.execute("SELECT value FROM ref.setting WHERE name = %s", (name,)).fetchone()
    return row["value"]  # type: ignore[index,call-overload]


# --- messages from the CRM -----------------------------------------------------

def case_created(conn: psycopg.Connection, m: dict) -> Receipt:
    """FR-01: open a request, or link it to an earlier report of the same problem."""
    if seen := _seen_before(conn, "CRM", m["message_id"]):
        return seen
    kind = conn.execute("SELECT default_division FROM ref.request_type WHERE code = %s", (m["request_type"],)).fetchone()
    if not kind:
        raise refused("unknown_request_type", f"Request type {m['request_type']} is not set up", field="request_type")
    # Two reports of one problem can arrive together, so take turns per place.
    conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"place:{m['request_type']}:{m['location_key']}",))
    if conn.execute("SELECT 1 FROM core.request WHERE crm_case_id = %s", (m["case_id"],)).fetchone():
        raise Problem(409, "case_exists", "This case is already open", f"Case {m['case_id']} was already received")
    earlier = conn.execute("""SELECT id, reference, division FROM core.request
        WHERE request_type = %s AND location_key = %s AND status <> 'CLOSED' AND duplicate_of IS NULL
          AND created_at > now() - make_interval(days => %s)
        ORDER BY created_at LIMIT 1 FOR UPDATE""",
                           (m["request_type"], m["location_key"], _setting(conn, "duplicate_window_days"))).fetchone()
    division = earlier["division"] if earlier else (m.get("division") or kind["default_division"])  # type: ignore[call-overload]
    if not conn.execute("SELECT 1 FROM ref.division WHERE code = %s", (division,)).fetchone():
        raise refused("unknown_division", f"Team {division} is not set up", field="division")
    new: Row = conn.execute("""INSERT INTO core.request
            (request_type, division, location_key, crm_case_id, trace_id, scenario, demo_run)
        VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING *""",
                            (m["request_type"], division, m["location_key"], m["case_id"],
                             log.trace_id.get() or uuid.uuid4().hex, m.get("scenario"), m.get("demo_run"))).fetchone()  # type: ignore[assignment]
    log.trace_id.set(new["trace_id"])
    _event(conn, new, "case.created", "CRM", "A resident reported a problem",
           message_id=m["message_id"], occurred_at=m["occurred_at"])
    if earlier:
        _event(conn, new, "request.linked", "CIVICLOOP",
               f"Same problem as {earlier['reference']}, reported earlier", to_status="LINKED")  # type: ignore[call-overload]
        conn.execute("UPDATE core.request SET status = 'LINKED', duplicate_of = %s WHERE id = %s", (earlier["id"], new["id"]))  # type: ignore[call-overload]
        detail = f"Linked to {earlier['reference']}"  # type: ignore[call-overload]
    else:
        _open_order(conn, new, division, "New request")
        detail = "Request opened"
    _tell_crm(conn, new["id"])
    return _file(conn, "CRM", m["message_id"], "case.created", _plain(m), "APPLIED", detail, new)


def case_withdrawn(conn: psycopg.Connection, m: dict) -> Receipt:
    """FR-10: the resident no longer needs the request."""
    if seen := _seen_before(conn, "CRM", m["message_id"]):
        return seen
    request: Row | None = conn.execute("SELECT * FROM core.request WHERE crm_case_id = %s FOR UPDATE", (m["case_id"],)).fetchone()  # type: ignore[assignment]
    if not request:
        raise Problem(404, "case_not_found", "We do not know this case", f"Case {m['case_id']} was never received")
    log.trace_id.set(request["trace_id"])
    linked = conn.execute("SELECT count(*) AS n FROM core.request WHERE duplicate_of = %s AND status <> 'CLOSED'",
                          (request["id"],)).fetchone()["n"]  # type: ignore[index,call-overload]
    d = decide_withdrawal(request["status"], linked)
    applied = d.action is Action.CLOSE
    _event(conn, request, "case.withdrawn", "CRM", d.detail, applied=applied, to_status=d.to_status,
           message_id=m["message_id"], occurred_at=m["occurred_at"])
    if applied:
        order: Row | None = conn.execute("SELECT * FROM core.work_order WHERE request_id = %s AND status = 'OPEN' FOR UPDATE",
                                         (request["id"],)).fetchone()  # type: ignore[assignment]
        if order:
            _end_order(conn, order, "DONE")
            _cancel_remote_order(conn, request, order, "The resident withdrew the request")
        _close(conn, request, "WITHDRAWN", None)
    return _file(conn, "CRM", m["message_id"], "case.withdrawn", _plain(m),
                 "APPLIED" if applied else "IGNORED", d.detail, request)


# --- messages from the work-order system -----------------------------------------

def work_event(conn: psycopg.Connection, m: dict) -> Receipt:
    """FR-03 to FR-07: apply one update from a division."""
    if seen := _seen_before(conn, "WORK", m["message_id"]):
        return seen
    order: Row | None = conn.execute("SELECT * FROM core.work_order WHERE correlation_id = %s", (m["correlation_id"],)).fetchone()  # type: ignore[assignment]
    if not order:
        raise Problem(404, "order_not_found", "We do not know this work order",
                      f"No work order has the key {m['correlation_id']}")
    # Always lock the request first, then its order, so two updates cannot deadlock.
    request: Row = conn.execute("SELECT * FROM core.request WHERE id = %s FOR UPDATE", (order["request_id"],)).fetchone()  # type: ignore[assignment]
    order = conn.execute("SELECT * FROM core.work_order WHERE id = %s FOR UPDATE", (order["id"],)).fetchone()  # type: ignore[assignment]
    assert order
    log.trace_id.set(request["trace_id"])
    code = m.get("outcome_code")
    outcome = None
    if code:
        o = conn.execute("SELECT code, family, needs_note FROM ref.outcome WHERE code = %s", (code,)).fetchone()
        if not o:
            raise refused("unknown_outcome", f"Outcome {code} is not on the approved list", rule="BR-04", field="outcome_code")
        outcome = Outcome(**o)  # type: ignore[arg-type]
    if m.get("target_division") and not conn.execute("SELECT 1 FROM ref.division WHERE code = %s", (m["target_division"],)).fetchone():
        raise refused("unknown_division", f"Team {m['target_division']} is not set up", rule="BR-06", field="target_division")

    d = decide_work(
        OrderState(request["status"], order["status"], order["last_sequence"], order["division"], order["order_no"] - 1),
        WorkMessage(WorkEvent(m["event"]), m["sequence"], outcome, m.get("note"), m.get("target_division"), m.get("reason")),
        _setting(conn, "max_reassignments"))

    applied = d.action is not Action.IGNORE
    target = d.extra.get("target_division")
    _event(conn, request, m["event"], "WORK", d.detail, applied=applied, to_status=d.to_status, to_division=target,
           message_id=m["message_id"], occurred_at=m["occurred_at"])
    if applied:
        conn.execute("""UPDATE core.work_order SET last_sequence = %s, external_id = coalesce(external_id, %s)
            WHERE id = %s""", (m["sequence"], m.get("order_id"), order["id"]))
    if order["status"] == "REPLACED" and m["event"] in (WorkEvent.ACCEPTED, WorkEvent.STARTED):
        # The old team reopened its order, so it may still send a crew. Tell it again.
        _cancel_remote_order(conn, request, order, "This work order was replaced. Another team has the request")
    match d.action:
        case Action.MOVE:
            if request["status"] != d.to_status:
                conn.execute("UPDATE core.request SET status = %s WHERE id = %s", (d.to_status, request["id"]))
                _tell_crm(conn, request["id"])
        case Action.CLOSE:
            _end_order(conn, order, "DONE")
            _close(conn, request, code, (m.get("note") or "").strip() or None)  # type: ignore[arg-type]
        case Action.REASSIGN:
            # BR-06: one reference number, a new work order, the old one ended.
            _end_order(conn, order, "REPLACED")
            _cancel_remote_order(conn, request, order, "Moved to another team")
            conn.execute("UPDATE core.request SET status = 'ASSIGNED', division = %s WHERE id = %s", (target, request["id"]))
            conn.execute("UPDATE core.request SET division = %s WHERE duplicate_of = %s AND status <> 'CLOSED'", (target, request["id"]))
            _open_order(conn, request, target, m["reason"])  # type: ignore[arg-type]
            _tell_crm(conn, request["id"])
        case Action.REVIEW:
            conn.execute("UPDATE core.request SET needs_review = true WHERE id = %s", (request["id"],))
            _tell_crm(conn, request["id"])
    return _file(conn, "WORK", m["message_id"], m["event"], _plain(m), "APPLIED" if applied else "IGNORED", d.detail, request)


def supervisor_assign(conn: psycopg.Connection, reference: str, division: str, reason: str, actor: str) -> None:
    """FR-09: a supervisor settles a disagreement between two teams."""
    request: Row | None = conn.execute("SELECT * FROM core.request WHERE reference = %s FOR UPDATE", (reference,)).fetchone()  # type: ignore[assignment]
    if not request:
        raise Problem(404, "request_not_found", "No such request", f"{reference} does not exist")
    if not request["needs_review"]:
        raise Problem(409, "no_review_needed", "Nothing to decide", f"{reference} is not waiting for a supervisor")
    if not conn.execute("SELECT 1 FROM ref.division WHERE code = %s", (division,)).fetchone():
        raise refused("unknown_division", f"Team {division} is not set up", field="division")
    log.trace_id.set(request["trace_id"])
    _event(conn, request, "supervisor.assigned", "OPERATOR", f"{actor} decided: {reason}", to_status="ASSIGNED", to_division=division)
    order: Row | None = conn.execute("SELECT * FROM core.work_order WHERE request_id = %s AND status = 'OPEN' FOR UPDATE",
                                     (request["id"],)).fetchone()  # type: ignore[assignment]
    if order:
        _end_order(conn, order, "REPLACED")
        _cancel_remote_order(conn, request, order, "A supervisor moved the request")
    conn.execute("UPDATE core.request SET status = 'ASSIGNED', division = %s, needs_review = false WHERE id = %s",
                 (division, request["id"]))
    _open_order(conn, request, division, reason)
    _tell_crm(conn, request["id"])


def order_confirmed(conn: psycopg.Connection, correlation_id: str, external_id: str) -> None:
    """The work system saved our order. A faster update may already have moved the request on."""
    order: Row | None = conn.execute("SELECT * FROM core.work_order WHERE correlation_id = %s", (correlation_id,)).fetchone()  # type: ignore[assignment]
    assert order
    request: Row = conn.execute("SELECT * FROM core.request WHERE id = %s FOR UPDATE", (order["request_id"],)).fetchone()  # type: ignore[assignment]
    conn.execute("UPDATE core.work_order SET external_id = %s WHERE id = %s", (external_id, order["id"]))
    if request["status"] == "RECEIVED":
        _event(conn, request, "order.confirmed", "CIVICLOOP", "The team's system received the work order", to_status="ASSIGNED")
        conn.execute("UPDATE core.request SET status = 'ASSIGNED' WHERE id = %s", (request["id"],))
        _tell_crm(conn, request["id"])


def _plain(m: dict) -> dict:
    return json.loads(json.dumps(m, default=str))
