"""Reads that build the three views of one request: resident, process and system."""

from typing import Any

import psycopg

from .wording import resident_view, update_line

Rows = list[dict[str, Any]]

# Which rule decided each step. Shown in the process view; see docs/business/decision-tables.md.
RULES = {
    "case.created": None, "request.linked": "BR-05", "order.confirmed": "BR-01", "order.accepted": "BR-01",
    "order.started": "BR-01", "order.completed": "BR-02", "order.cancelled": "BR-04",
    "order.wrong_division": "BR-06", "linked.closed": "BR-05", "case.withdrawn": "BR-09", "supervisor.assigned": "BR-07",
}
STEP_NAMES = {
    "case.created": "Report received", "request.linked": "Joined to an earlier report",
    "order.confirmed": "Work order created", "order.accepted": "Team accepted", "order.started": "Work started",
    "order.completed": "Closed: work done", "order.cancelled": "Closed: work not done",
    "order.wrong_division": "Moved to another team", "linked.closed": "Joined report closed",
    "case.withdrawn": "Resident withdrew", "supervisor.assigned": "Supervisor chose a team",
}

_REQUEST = """
SELECT r.*, t.name AS problem, d.name AS division_name, d.resident_name AS team, s.label AS status_label,
       o.family, o.label AS outcome_label, o.resident_text, o.next_step, p.reference AS linked_to,
       (SELECT count(*) - 1 FROM core.work_order w WHERE w.request_id = coalesce(r.duplicate_of, r.id)) AS moves
FROM core.request r
JOIN ref.request_type t ON t.code = r.request_type
JOIN ref.division d ON d.code = r.division
JOIN ref.status s ON s.code = r.status
LEFT JOIN ref.outcome o ON o.code = r.outcome_code
LEFT JOIN core.request p ON p.id = r.duplicate_of
"""


def find(conn: psycopg.Connection, reference: str) -> dict[str, Any] | None:
    return conn.execute(_REQUEST + " WHERE r.reference = %s", (reference,)).fetchone()  # type: ignore[return-value]


def three_views(conn: psycopg.Connection, r: dict[str, Any]) -> dict[str, Any]:
    events: Rows = conn.execute("""SELECT e.*, d.resident_name AS team, d.name AS division_name, s.label AS to_label
        FROM core.event e JOIN ref.division d ON d.code = e.to_division JOIN ref.status s ON s.code = e.to_status
        WHERE e.request_id = %s ORDER BY e.id""", (r["id"],)).fetchall()  # type: ignore[assignment]
    updates = [{"at": e["recorded_at"], "text": text} for e in events if e["applied"]
               and (text := update_line(e["kind"], to_division=e["to_division"], team=e["team"]))]
    return {
        "reference": r["reference"], "trace_id": r["trace_id"], "status": r["status"],
        "status_label": r["status_label"], "data_class": r["data_class"],
        "resident": resident_view(r, updates),
        "process": {
            "division": r["division_name"], "linked_to": r["linked_to"], "handovers": max(r["moves"], 0),
            "needs_review": r["needs_review"], "outcome": r["outcome_label"],
            "steps": [{"at": e["recorded_at"], "source": e["source"], "step": STEP_NAMES.get(e["kind"], e["kind"]),
                       "status": e["to_label"], "division": e["division_name"], "rule": RULES.get(e["kind"]) if e["applied"] else "BR-08",
                       "applied": e["applied"], "detail": e["detail"]} for e in events]},
        "system": {"messages": system_messages(conn, r["id"])},
    }


def system_messages(conn: psycopg.Connection, request_id: Any) -> Rows:
    """Every message about one request, in and out, with each failed attempt."""
    return conn.execute("""
        SELECT * FROM (
            SELECT i.received_at AS at, 'IN' AS direction, i.source AS system, i.kind AS message, i.message_id AS id,
                   i.result, i.reason AS detail, 1 AS attempt, NULL::int AS duration_ms, NULL::int AS http_status, i.repeats
            FROM msg.inbox i WHERE i.request_id = %(id)s
            UNION ALL
            SELECT a.started_at, 'OUT', o.target, o.operation, o.id::text, a.result,
                   CASE WHEN a.error IS NOT NULL THEN a.error_kind || ': ' || a.error END,
                   a.attempt_no, a.duration_ms, a.http_status, 0
            FROM msg.delivery_attempt a JOIN msg.outbox o ON o.id = a.outbox_id WHERE o.request_id = %(id)s
            UNION ALL
            SELECT o.created_at, 'OUT', o.target, o.operation, o.id::text, 'WAITING', NULL, 1, NULL, NULL, 0
            FROM msg.outbox o WHERE o.request_id = %(id)s AND o.state = 'PENDING' AND o.attempts = 0
        ) m ORDER BY at, id""", {"id": request_id}).fetchall()  # type: ignore[return-value]
