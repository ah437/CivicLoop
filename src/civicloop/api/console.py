"""The operations console: for the person who keeps the service running."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field

from .. import log, outbox, security, service, views
from ..db import transaction
from ..errors import Problem
from .deps import COOKIE, Config, Conn, Pool, limit, operator

router = APIRouter(prefix="/console/v1", tags=["Console"])
logger = log.get("civicloop.console")
Viewer = Annotated[dict[str, Any], Depends(operator())]
Operator = Annotated[dict[str, Any], Depends(operator("operator"))]
MAX_FAILURES, LOCK_MINUTES, SESSION_MINUTES = 5, 15, 480


class Login(BaseModel):
    username: Annotated[str, Field(max_length=40)]
    password: Annotated[str, Field(max_length=200)]


@router.post("/session", dependencies=[Depends(limit(10, 60))])
def sign_in(body: Login, p: Pool, s: Config, response: Response) -> dict:
    refused = Problem(401, "sign_in_refused", "Sign-in refused", "The name or password is wrong, or the account is locked")
    with transaction(p) as conn:
        row: Any = conn.execute("""SELECT *, locked_until > now() AS locked FROM sec.operator
            WHERE username = %s AND active FOR UPDATE""", (body.username,)).fetchone()
        ok = security.check_secret(body.password, row["password_hash"] if row else security.DUMMY_HASH)
        if row and not row["locked"]:
            if ok:
                conn.execute("UPDATE sec.operator SET failed_attempts = 0, locked_until = NULL, last_login_at = now() WHERE username = %s", (body.username,))
            else:
                failures = row["failed_attempts"] + 1
                lock = failures >= MAX_FAILURES
                conn.execute("""UPDATE sec.operator SET failed_attempts = %s,
                    locked_until = CASE WHEN %s THEN now() + make_interval(mins => %s) END WHERE username = %s""",
                             (0 if lock else failures, lock, LOCK_MINUTES, body.username))
        good = bool(row and ok and not row["locked"])
        outbox.audit(conn, body.username, "session.started" if good else "session.refused")
    if not good:
        raise refused
    response.set_cookie(COOKIE, security.make_token(s.signing_key, row["username"], "console", SESSION_MINUTES),
                        max_age=SESSION_MINUTES * 60, httponly=True, samesite="strict", secure=s.secure_cookies, path="/console")
    return {"username": row["username"], "role": row["role"]}


@router.delete("/session", status_code=204)
def sign_out(response: Response, _: Viewer) -> None:
    response.delete_cookie(COOKIE, path="/console")


@router.get("/session")
def who(user: Viewer) -> dict:
    return user


@router.get("/summary")
def summary(conn: Conn, _: Viewer) -> dict:
    """The first screen of an investigation: is anything stuck, late or down?"""
    return {
        "messages": conn.execute("""SELECT
            count(*) FILTER (WHERE state = 'PENDING')::int AS waiting,
            count(*) FILTER (WHERE state = 'PARKED')::int AS parked,
            count(*) FILTER (WHERE state = 'SENT' AND sent_at > now() - interval '24 hours')::int AS sent_24h,
            count(*) FILTER (WHERE state = 'SENT' AND sent_at > now() - interval '24 hours'
                             AND sent_at - created_at <= interval '60 seconds')::int AS on_time_24h,
            coalesce(extract(epoch FROM now() - min(created_at) FILTER (WHERE state = 'PENDING')), 0)::int AS oldest_waiting_seconds
            FROM msg.outbox""").fetchone(),
        "health": conn.execute("""SELECT DISTINCT ON (component) component, healthy, latency_ms, detail, checked_at
            FROM ops.health_check ORDER BY component, checked_at DESC""").fetchall(),
        "worker_seen_at": conn.execute("SELECT max(seen_at) AS at FROM ops.worker_heartbeat").fetchone()["at"],  # type: ignore[index,call-overload]
        "refused_24h": conn.execute("""SELECT count(*)::int AS n FROM msg.inbox WHERE result = 'REJECTED'
            AND received_at > now() - interval '24 hours'""").fetchone()["n"],  # type: ignore[index,call-overload]
        "reviews": conn.execute("""SELECT r.reference, t.name AS problem, d.name AS division, r.updated_at FROM core.request r
            JOIN ref.request_type t ON t.code = r.request_type JOIN ref.division d ON d.code = r.division
            WHERE needs_review AND status <> 'CLOSED' ORDER BY r.updated_at LIMIT 50""").fetchall(),
        "reconciliation": conn.execute("""SELECT DISTINCT ON (system) system, run_at, ours, theirs, matched, in_flight, differences
            FROM msg.reconciliation ORDER BY system, run_at DESC""").fetchall()}


@router.get("/parked")
def parked(conn: Conn, _: Viewer) -> list:
    """Messages that need a person, with how many others wait behind each."""
    return conn.execute("""SELECT o.id, r.reference, r.trace_id, o.target, o.operation, o.attempts, o.last_error, o.created_at, o.payload,
            (SELECT count(*) FROM msg.outbox w WHERE w.stream_key = o.stream_key AND w.state = 'PENDING' AND w.id > o.id)::int AS behind
        FROM msg.outbox o JOIN core.request r ON r.id = o.request_id WHERE o.state = 'PARKED' ORDER BY o.id LIMIT 100""").fetchall()


@router.get("/refused")
def refused_messages(conn: Conn, _: Viewer) -> list:
    return conn.execute("""SELECT i.source, i.message_id, i.kind, i.reason, i.payload, i.repeats, i.received_at, r.reference
        FROM msg.inbox i LEFT JOIN core.request r ON r.id = i.request_id
        WHERE i.result = 'REJECTED' ORDER BY i.received_at DESC LIMIT 100""").fetchall()


@router.post("/parked/{outbox_id}/replay")
def replay(outbox_id: int, p: Pool, user: Operator) -> dict:
    with transaction(p) as conn:
        if not outbox.replay(conn, outbox_id, user["username"]):
            raise Problem(409, "not_parked", "Nothing to replay", f"Message {outbox_id} is not parked")
    return {"id": outbox_id, "state": "PENDING"}


class Reason(BaseModel):
    reason: Annotated[str, Field(min_length=5, max_length=300)]


@router.post("/parked/{outbox_id}/skip")
def skip(outbox_id: int, body: Reason, p: Pool, user: Operator) -> dict:
    with transaction(p) as conn:
        if not outbox.skip(conn, outbox_id, body.reason, user["username"]):
            raise Problem(409, "not_parked", "Nothing to skip", f"Message {outbox_id} is not parked")
    return {"id": outbox_id, "state": "SKIPPED"}


@router.get("/search")
def search(q: Annotated[str, Field(min_length=3, max_length=80)], conn: Conn, _: Viewer) -> list:
    """Find a request by reference, trace number, case or work order key."""
    return conn.execute("""SELECT r.reference, r.trace_id, r.crm_case_id, s.label AS status, r.created_at
        FROM core.request r JOIN ref.status s ON s.code = r.status
        WHERE r.reference = upper(%(q)s) OR r.trace_id = %(q)s OR r.crm_case_id = %(q)s
           OR r.id = (SELECT request_id FROM core.work_order WHERE correlation_id = upper(%(q)s) OR external_id = %(q)s LIMIT 1)
        ORDER BY r.created_at DESC LIMIT 20""", {"q": q.strip()}).fetchall()


@router.get("/recent")
def recent(conn: Conn, _: Viewer) -> list:
    return conn.execute("""SELECT r.reference, r.trace_id, r.crm_case_id, s.label AS status, r.created_at
        FROM core.request r JOIN ref.status s ON s.code = r.status ORDER BY r.created_at DESC LIMIT 15""").fetchall()


@router.get("/requests/{reference}")
def one_request(reference: str, conn: Conn, _: Viewer) -> dict:
    r = views.find(conn, reference)
    if not r:
        raise Problem(404, "request_not_found", "No such request", f"{reference} does not exist")
    return views.three_views(conn, r)


class Assignment(Reason):
    division: Annotated[str, Field(pattern=r"^[A-Z_]{2,40}$")]


@router.post("/requests/{reference}/assign")
def assign(reference: str, body: Assignment, p: Pool, user: Operator) -> dict:
    """BR-07: a supervisor picks the team after two moves."""
    with transaction(p) as conn:
        service.supervisor_assign(conn, reference, body.division, body.reason, user["username"])
        outbox.audit(conn, user["username"], "request.assigned", reference, body.model_dump())
    return {"reference": reference, "division": body.division}


@router.get("/audit")
def audit_log(conn: Conn, _: Viewer) -> list:
    return conn.execute("SELECT at, actor, action, target, detail FROM sec.audit ORDER BY id DESC LIMIT 100").fetchall()
