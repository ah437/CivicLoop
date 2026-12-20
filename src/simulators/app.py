"""The two simulated systems and the controls that drive them.

The /control paths are for the demonstration and the tests. They must never be
reachable from outside: the web server does not forward them.
"""

import hmac
import json
import os
import re
import secrets
import string
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Annotated, Any, Literal

import httpx
from fastapi import APIRouter, FastAPI, Form, Header, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from .faults import Faults, Kind
from .notify import Notifier
from .scenarios import STORIES, Step
from .store import Store

PAGE = 200
CASE_FIELDS = {"Status", "Subject", "CivicLoop_Reference__c", "CivicLoop_Division__c", "CivicLoop_Outcome__c",
               "CivicLoop_Outcome_Note__c", "CivicLoop_Linked_To__c", "CivicLoop_Needs_Review__c"}
CASE_STATUSES = {"New", "Assigned", "Working", "Linked", "Closed"}
ORDER_FIELDS = {"correlation_id", "correlation_display", "short_description", "assignment_group", "state",
                "u_reference", "u_location", "u_trace_id", "work_notes", "u_outcome_code"}


def now() -> str:
    return datetime.now(UTC).isoformat()


class Fail(Exception):
    def __init__(self, status: int, body: Any, headers: dict[str, str] | None = None):
        self.status, self.body, self.headers = status, body, headers


class World:
    """Everything both systems share: records, faults, tokens and the outgoing events."""

    def __init__(self, store: Store, notifier: Notifier, secrets_: dict[str, tuple[str, str]], step: float, table: str, autoplay: bool = False):
        self.store, self.notifier, self.credentials = store, notifier, secrets_
        self.faults, self.tokens, self.step, self.table = Faults(), {}, step, table  # type: ignore[var-annotated]
        self.autoplay = autoplay

    def issue(self, system: str, client_id: str, secret: str) -> dict[str, Any]:
        good_id, good_secret = self.credentials[system]
        if not (hmac.compare_digest(client_id, good_id) and hmac.compare_digest(secret, good_secret)):
            raise Fail(400 if system == "CRM" else 401, {"error": "invalid_client", "error_description": "invalid client credentials"})
        token = secrets.token_hex(20)
        self.tokens[token] = (system, time.monotonic() + 1800)
        return {"access_token": token, "token_type": "Bearer", "expires_in": 1800}

    def gate(self, system: str, authorization: str, body: str = "") -> None:
        """The checks every data call passes: faults first, then the token."""
        if self.faults.hit(system, "slow", body):
            time.sleep(8)
        if self.faults.hit(system, "down", body):
            raise Fail(503, {"error": "Service unavailable"})
        if self.faults.hit(system, "busy", body):
            raise Fail(429, {"error": "Too many requests"}, {"Retry-After": "1"})
        owner, ends = self.tokens.get(authorization.removeprefix("Bearer "), (None, 0))
        if owner != system or ends < time.monotonic() or self.faults.hit(system, "reject_token", body):
            raise Fail(401, [{"errorCode": "INVALID_SESSION_ID", "message": "Session expired or invalid"}] if system == "CRM"
                       else {"error": {"message": "User Not Authenticated", "detail": "Required to provide Auth information"}, "status": "failure"})

    # --- the resident and the 311 agent ---

    def open_case(self, request_type: str, location: str, *, scenario: str | None = None, run_id: str | None = None,
                  division: str | None = None) -> str:
        alphabet = string.ascii_letters + string.digits
        case_id = "500SM" + "".join(secrets.choice(alphabet) for _ in range(13))
        self.store.put("case", case_id, {"Id": case_id, "Status": "New", "Subject": request_type, "Location": location,
                                         "CreatedDate": now(), **dict.fromkeys(CASE_FIELDS - {"Status", "Subject"})})
        body = {"event": "case.created", "message_id": f"{case_id}-created", "occurred_at": now(), "case_id": case_id,
                "request_type": request_type, "location_key": location}
        body |= {k: v for k, v in (("scenario", scenario), ("demo_run", run_id), ("division", division)) if v}
        self.notifier.later(0, lambda: self.notifier.post("CRM", "/v1/events/cases", body))
        return case_id

    # --- the crew ---

    def order_changed(self, order: dict[str, Any], step: Step, extra_repeat: bool = True) -> None:
        """A crew member changes the work order; ServiceNow sends one event for the change."""
        fresh = self.store.get("order", order["sys_id"])
        assert fresh
        fresh["sys_mod_count"] += 1
        fresh["state"] = {"order.accepted": "1", "order.started": "2", "order.completed": "3", "order.cancelled": "3"}.get(step.event, fresh["state"])
        fresh["u_outcome_code"] = step.outcome_code
        self.store.put("order", fresh["sys_id"], fresh)
        sequence = fresh["sys_mod_count"]
        body = {"event": step.event, "message_id": f"{fresh['sys_id']}-{sequence}", "occurred_at": now(),
                "correlation_id": fresh["correlation_id"], "order_id": fresh["sys_id"], "sequence": sequence}
        body |= {k: v for k, v in asdict(step).items() if k in ("outcome_code", "note", "target_division", "reason") and v}
        for i in range(1 + step.repeats):
            self.notifier.later(i * self.step / 2, lambda: self.notifier.post("WORK", "/v1/events/work-orders", body))

    def play_order(self, order: dict[str, Any]) -> None:
        plan = self.store.get("plan", order["u_location"])
        if not plan and self.autoplay:
            # A case from a real Salesforce org. One address has a crew that finds nothing; the rest get done.
            plan = {"scenario": "cancelled" if order["u_location"].startswith(STORIES["cancelled"].place) else "completed"}
        if not plan:
            return
        story = STORIES[plan["scenario"]]
        n = int(order["correlation_id"].rsplit("-", 1)[1])
        if n <= len(story.orders):
            at = 0.0
            for step in story.orders[n - 1]:
                at += step.wait * self.step
                self.notifier.later(at, lambda step=step: self.order_changed(order, step))  # type: ignore[misc]
        if late := story.late.get(n - 1):
            first = self.store.by_correlation("order", order["correlation_id"].rsplit("-", 1)[0] + f"-{n - 1}")[0]
            self.notifier.later(late.wait * self.step, lambda: self.order_changed(first, late))


def salesforce(w: World) -> APIRouter:
    r = APIRouter(prefix="/salesforce", tags=["Salesforce (simulated)"])

    @r.post("/services/oauth2/token")
    def token(client_id: Annotated[str, Form()], client_secret: Annotated[str, Form()], grant_type: Annotated[str, Form()]) -> dict:
        if w.faults.hit("CRM", "down"):
            raise Fail(503, {"error": "Service unavailable"})
        out = w.issue("CRM", client_id, client_secret)
        out.pop("expires_in")  # Salesforce does not say when a token ends
        return out | {"instance_url": "https://simulated.my.salesforce.example", "issued_at": str(int(time.time() * 1000))}

    @r.get("/services/data")
    def versions() -> list:
        if w.faults.hit("CRM", "down"):
            raise Fail(503, {"error": "Service unavailable"})
        return [{"label": "Simulated", "version": "62.0", "url": "/services/data/v62.0"}]

    @r.get("/services/data/{version}/")
    def resources(authorization: Annotated[str, Header()] = "") -> dict:
        w.gate("CRM", authorization)
        return {"sobjects": "/services/data/v62.0/sobjects", "query": "/services/data/v62.0/query"}

    @r.patch("/services/data/{version}/sobjects/Case/{case_id}", status_code=204)
    async def update(case_id: str, request: Request, authorization: Annotated[str, Header()] = "") -> Response:
        raw = (await request.body()).decode()
        return await run_in_threadpool(_update, case_id, raw, authorization)

    def _update(case_id: str, raw: str, authorization: str) -> Response:
        w.gate("CRM", authorization, raw)
        case = w.store.get("case", case_id)
        if not case:
            raise Fail(404, [{"errorCode": "NOT_FOUND", "message": "The requested resource does not exist"}])
        change = json.loads(raw)
        if unknown := set(change) - CASE_FIELDS:
            raise Fail(400, [{"errorCode": "INVALID_FIELD", "message": f"No such column '{min(unknown)}' on sobject of type Case"}])
        if w.faults.hit("CRM", "rename_field", raw):
            raise Fail(400, [{"errorCode": "INVALID_FIELD", "message": "No such column 'CivicLoop_Outcome__c' on sobject of type Case"}])
        if change.get("Status") not in CASE_STATUSES:
            raise Fail(400, [{"errorCode": "INVALID_OR_NULL_FOR_RESTRICTED_PICKLIST", "message": "Status: bad value for restricted picklist field"}])
        if change["Status"] == "Closed" and not change.get("CivicLoop_Outcome__c"):
            raise Fail(400, [{"errorCode": "FIELD_CUSTOM_VALIDATION_EXCEPTION", "message": "A closed case needs an outcome"}])
        w.store.put("case", case_id, case | change | {"LastModifiedDate": now()})
        if w.faults.hit("CRM", "lose_reply", raw):
            raise Fail(504, {"error": "The reply was lost after the work was done"})
        return Response(status_code=204)

    def _page(offset: int) -> dict:
        rows = [c for c in w.store.all("case") if c.get("CivicLoop_Reference__c")]
        part = [{k: c.get(k) for k in ("Id", "Status", "CivicLoop_Reference__c", "CivicLoop_Outcome__c", "CivicLoop_Division__c")}
                for c in rows[offset:offset + PAGE]]
        out: dict[str, Any] = {"totalSize": len(rows), "done": offset + PAGE >= len(rows), "records": part}
        if not out["done"]:
            out["nextRecordsUrl"] = f"/services/data/v62.0/query/01gSIM-{offset + PAGE}"
        return out

    @r.get("/services/data/{version}/query")
    def query(q: str, authorization: Annotated[str, Header()] = "") -> dict:
        w.gate("CRM", authorization)
        if not re.search(r"FROM Case WHERE CivicLoop_Reference__c != null$", q):
            raise Fail(400, [{"errorCode": "MALFORMED_QUERY", "message": "The simulator knows one query only"}])
        return _page(0)

    @r.get("/services/data/{version}/query/{cursor}")
    def more(cursor: str, authorization: Annotated[str, Header()] = "") -> dict:
        w.gate("CRM", authorization)
        return _page(int(cursor.rsplit("-", 1)[1]))

    return r


def servicenow(w: World) -> APIRouter:
    r = APIRouter(prefix="/servicenow", tags=["ServiceNow (simulated)"])
    path = f"/api/now/table/{w.table}"

    @r.post("/oauth_token.do")
    def token(client_id: Annotated[str, Form()], client_secret: Annotated[str, Form()], grant_type: Annotated[str, Form()]) -> dict:
        if w.faults.hit("WORK", "down"):
            raise Fail(503, {"error": "Service unavailable"})
        return w.issue("WORK", client_id, client_secret) | {"scope": "useraccount"}

    def _shape(row: dict[str, Any], fields: str, renamed: bool) -> dict[str, Any]:
        keep = {k: "" if v is None else str(v) for k, v in row.items() if not (renamed and k == "correlation_id")}
        return {k: v for k, v in keep.items() if not fields or k in fields.split(",")}

    @r.get(path)
    def find(authorization: Annotated[str, Header()] = "", sysparm_query: str = "", sysparm_limit: int = 10000,
             sysparm_offset: int = 0, sysparm_fields: str = "") -> dict:
        w.gate("WORK", authorization, sysparm_query)
        renamed = w.faults.hit("WORK", "rename_field", sysparm_query)
        if not renamed and (m := re.fullmatch(r"correlation_id=(.+)", sysparm_query)):
            rows = w.store.by_correlation("order", m[1])
        else:
            rows = w.store.all("order")  # an unknown field in a filter is ignored, as in the real product
            if not renamed and "ORDERBYcorrelation_id" in sysparm_query:
                rows = sorted((o for o in rows if (o["correlation_id"] or "").startswith("CL-")), key=lambda o: o["correlation_id"])
        return {"result": [_shape(o, sysparm_fields, renamed) for o in rows[sysparm_offset:sysparm_offset + sysparm_limit]]}

    @r.post(path, status_code=201)
    async def create(request: Request, authorization: Annotated[str, Header()] = "") -> dict:
        by_name = request.query_params.get("sysparm_input_display_value") == "true"
        return await run_in_threadpool(_create, (await request.body()).decode(), authorization, by_name)

    def _create(raw: str, authorization: str, by_name: bool) -> dict:
        w.gate("WORK", authorization, raw)
        renamed = w.faults.hit("WORK", "rename_field", raw)
        given = {k: v for k, v in json.loads(raw).items() if k in ORDER_FIELDS and not (renamed and k == "correlation_id")}
        if not by_name:
            given["assignment_group"] = None   # a name is not a sys_id, so the real product leaves this empty
        row: dict[str, Any] = dict.fromkeys(ORDER_FIELDS) | given | {"sys_id": secrets.token_hex(16), "state": "1", "sys_mod_count": 0,
                                                     "sys_created_on": now()}
        w.store.put("order", row["sys_id"], row)
        if not renamed:
            w.play_order(row)
        if w.faults.hit("WORK", "lose_reply", raw):
            raise Fail(504, {"error": "The reply was lost after the work was done"})
        return {"result": _shape(row, "", renamed)}

    @r.patch(path + "/{sys_id}")
    async def change(sys_id: str, request: Request, authorization: Annotated[str, Header()] = "") -> dict:
        return await run_in_threadpool(_change, sys_id, (await request.body()).decode(), authorization)

    def _change(sys_id: str, raw: str, authorization: str) -> dict:
        w.gate("WORK", authorization, raw)
        row = w.store.get("order", sys_id)
        if not row:
            raise Fail(404, {"error": {"message": "No Record found", "detail": "Record doesn't exist or ACL restricts it"}, "status": "failure"})
        row |= {k: v for k, v in json.loads(raw).items() if k in ORDER_FIELDS} | {"sys_mod_count": row["sys_mod_count"] + 1}
        w.store.put("order", sys_id, row)
        return {"result": _shape(row, "", False)}

    return r


class ScenarioStart(BaseModel):
    scenario: Literal["completed", "duplicate", "wrong-division", "cancelled", "system-down"]
    run_id: str


class CaseStart(BaseModel):
    request_type: str
    location: str
    scenario: str | None = None


class FaultStart(BaseModel):
    system: Literal["CRM", "WORK"]
    kind: Kind
    calls: int | None = None
    seconds: float | None = None
    match: str | None = None


def control(w: World) -> APIRouter:
    r = APIRouter(prefix="/control", tags=["Controls"])

    @r.post("/scenarios", status_code=202)
    def play(body: ScenarioStart) -> dict:
        story = STORIES[body.scenario]
        # Each run gets its own place, so visitors never join each other's reports.
        place = f"{story.place} [{body.run_id[:8]}]"
        w.store.put("plan", place, {"scenario": body.scenario})
        if story.failed_creates:
            w.faults.add("WORK", "down", calls=story.failed_creates, match=f'"u_location":"{place}"')
        for i in range(story.reports):
            w.notifier.later(i * w.step * 2.5, lambda: w.open_case(story.request_type, place, scenario=body.scenario,
                                                                   run_id=body.run_id, division=story.division))
        return {"place": place}

    @r.post("/cases", status_code=201)
    def case(body: CaseStart) -> dict:
        if body.scenario:
            w.store.put("plan", body.location, {"scenario": body.scenario})
        return {"case_id": w.open_case(body.request_type, body.location)}

    @r.post("/faults", status_code=201)
    def fault(body: FaultStart) -> dict:
        w.faults.add(body.system, body.kind, body.calls, body.seconds, body.match)
        return {"status": "active"}

    @r.delete("/faults", status_code=204)
    def clear() -> None:
        w.faults.clear()

    @r.get("/records/{kind}")
    def records(kind: Literal["case", "order"]) -> list:
        return w.store.all(kind)

    return r


def create_app(*, store_path: str | None = None, transport: httpx.BaseTransport | None = None, step: float | None = None) -> FastAPI:
    env = os.environ
    store = Store(store_path or env.get("SIMULATOR_DB", "simulators.db"))
    notifier = Notifier(env.get("CIVICLOOP_URL", "http://localhost:8000"),
                        {"CRM": ("crm-simulator", env["SIM_CRM_EVENT_SECRET"]), "WORK": ("work-simulator", env["SIM_WORK_EVENT_SECRET"])}, transport)
    w = World(store, notifier, {"CRM": (env.get("CRM_CLIENT_ID", "civicloop"), env["CRM_CLIENT_SECRET"]),
                                "WORK": (env.get("WORK_CLIENT_ID", "civicloop"), env["WORK_CLIENT_SECRET"])},
              step if step is not None else float(env.get("SCENARIO_STEP_SECONDS", "1.2")),
              env.get("SERVICENOW_TABLE", "u_civicloop_work_order"), env.get("SIM_AUTOPLAY", "").lower() == "true")

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        notifier.close()

    app = FastAPI(title="Simulated Salesforce and ServiceNow", lifespan=lifespan)
    app.state.world = w

    @app.exception_handler(Fail)
    def on_fail(_: Request, e: Fail) -> JSONResponse:
        return JSONResponse(e.body, e.status, e.headers)

    @app.get("/healthz")
    def alive() -> dict:
        return {"status": "ok"}

    app.include_router(salesforce(w))
    app.include_router(servicenow(w))
    app.include_router(control(w))
    return app
