"""Endpoints for the two outside systems. Contract: docs/architecture/api.md."""

from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Form
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from .. import security, service, views
from ..db import transaction
from ..errors import Problem
from .deps import Config, Conn, Pool, client_with, limit

router = APIRouter()
Short = Annotated[str, Field(min_length=1, max_length=80)]
Code = Annotated[str, Field(pattern=r"^[A-Z_]{2,40}$")]


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    message_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9._:-]{8,80}$", examples=["crm-0001-created"])]
    occurred_at: AwareDatetime


class CaseEvent(Message):
    event: Literal["case.created", "case.withdrawn"]
    case_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9]{15,18}$", examples=["5003t00002AbCdEAAV"])]
    request_type: Code | None = None
    location_key: Annotated[str, Field(min_length=3, max_length=60)] | None = None
    division: Code | None = None
    scenario: Annotated[str, Field(max_length=30)] | None = None
    demo_run: Annotated[str, Field(pattern=r"^[0-9a-f-]{36}$")] | None = None


class WorkOrderEvent(Message):
    event: Literal["order.accepted", "order.started", "order.completed", "order.cancelled", "order.wrong_division"]
    correlation_id: Annotated[str, Field(pattern=r"^CL-\d{4}-\d{6,}-\d+$", examples=["CL-2026-001001-1"])]
    order_id: Short | None = None
    sequence: Annotated[int, Field(ge=1, le=1_000_000, description="Goes up with every change to the work order")]
    outcome_code: Code | None = None
    note: Annotated[str, Field(max_length=500)] | None = None
    target_division: Code | None = None
    reason: Annotated[str, Field(max_length=300)] | None = None


class Receipt(BaseModel):
    result: Literal["APPLIED", "IGNORED"]
    detail: str
    reference: str | None
    repeat: bool


class Token(BaseModel):
    access_token: str
    token_type: Literal["Bearer"] = "Bearer"
    expires_in: int
    scope: str


PROBLEMS: dict[int | str, dict[str, Any]] = {
    401: {"description": "No valid token"}, 403: {"description": "The token lacks the scope"},
    404: {"description": "Unknown case or work order"}, 409: {"description": "Conflicts with what is saved"},
    422: {"description": "Breaks the contract or a business rule"}, 503: {"description": "Try again later"}}


@router.post("/oauth/token", response_model=Token, tags=["Sign in"], dependencies=[Depends(limit(30, 60))])
def token(p: Pool, s: Config, grant_type: Annotated[str, Form()], client_id: Annotated[str, Form(max_length=80)],
          client_secret: Annotated[str, Form(max_length=200)]) -> Token:
    """Exchange a client id and secret for a short-lived token (OAuth 2.0 client credentials)."""
    if grant_type != "client_credentials":
        raise Problem(400, "unsupported_grant", "Not supported", "Use grant_type=client_credentials")
    with p.connection() as conn:
        row: dict[str, Any] | None = conn.execute(  # type: ignore[assignment]
            "SELECT secret_hash, scopes FROM sec.api_client WHERE client_id = %s AND active", (client_id,)).fetchone()
    if not security.check_secret(client_secret, row["secret_hash"] if row else security.DUMMY_HASH) or not row:
        raise Problem(401, "client_invalid", "Sign-in refused", "The client id or secret is wrong")
    with transaction(p) as conn:
        conn.execute("UPDATE sec.api_client SET last_used_at = now() WHERE client_id = %s", (client_id,))
    scope = " ".join(row["scopes"])
    return Token(access_token=security.make_token(s.signing_key, client_id, "api", s.token_minutes, scope=scope),
                 expires_in=s.token_minutes * 60, scope=scope)


def _apply(p: Any, source: str, m: BaseModel, handler: Any) -> dict:
    data = m.model_dump()
    try:
        with transaction(p) as conn:
            return handler(conn, data).body()
    except Problem as e:
        if e.status == 422:  # keep it, so support can see what was refused and why
            with transaction(p) as conn:
                key, col = (data["correlation_id"], "correlation_id") if source == "WORK" else (None, None)
                row = conn.execute("SELECT request_id FROM core.work_order WHERE correlation_id = %s", (key,)).fetchone() if col else None
                service.file_rejection(conn, source, data["message_id"], data["event"], service._plain(data), e,
                                       row["request_id"] if row else None)  # type: ignore[call-overload]
        raise


@router.post("/v1/events/cases", response_model=Receipt, tags=["Events"], responses=PROBLEMS)
def case_event(m: CaseEvent, p: Pool, _: Annotated[str, Depends(client_with("events:crm"))]) -> dict:
    """A resident's case was created or withdrawn in the CRM."""
    if m.event == "case.created":
        if not m.request_type or not m.location_key:
            raise Problem(422, "invalid_message", "The message does not match the contract",
                          "case.created needs request_type and location_key")
        return _apply(p, "CRM", m, service.case_created)
    return _apply(p, "CRM", m, service.case_withdrawn)


@router.post("/v1/events/work-orders", response_model=Receipt, tags=["Events"], responses=PROBLEMS)
def work_order_event(m: WorkOrderEvent, p: Pool, _: Annotated[str, Depends(client_with("events:work"))]) -> dict:
    """A division changed a work order."""
    return _apply(p, "WORK", m, service.work_event)


@router.get("/v1/requests/{reference}", tags=["Requests"], responses=PROBLEMS)
def read_request(reference: str, conn: Conn, _: Annotated[str, Depends(client_with("requests:read"))]) -> dict:
    """One request with its history, work orders and messages."""
    r = views.find(conn, reference)
    if not r:
        raise Problem(404, "request_not_found", "No such request", f"{reference} does not exist")
    return views.three_views(conn, r)


class ServiceDay(BaseModel):
    date: Any
    messages: int
    sent: int
    parked: int
    within_target: int
    p95_seconds: float | None
    failed_attempts: int


@router.get("/v1/metrics/daily", response_model=list[ServiceDay], tags=["Metrics"], responses=PROBLEMS)
def daily(conn: Conn, _: Annotated[str, Depends(client_with("metrics:read"))], since: datetime | None = None) -> Any:
    """Delivery figures per day: the same view the Power BI report reads."""
    return conn.execute("SELECT * FROM report.daily_service WHERE date >= coalesce(%s::date, date '2026-12-01') ORDER BY date",
                        (since,)).fetchall()


