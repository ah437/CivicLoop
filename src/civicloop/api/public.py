"""Open endpoints: health, the demonstration and the open-data page. No personal data."""

import re
import uuid
from typing import Annotated, Any, Literal

import httpx
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from .. import __version__, log, views
from ..db import transaction
from ..errors import Problem
from .deps import Config, Conn, Pool, limit

router = APIRouter()
logger = log.get("civicloop.demo")
Scenario = Literal["completed", "duplicate", "wrong-division", "cancelled", "system-down"]


@router.get("/healthz", tags=["Health"])
def alive() -> dict:
    """The process is running. Checks nothing else."""
    return {"status": "ok", "version": __version__}


@router.get("/readyz", tags=["Health"])
def ready(conn: Conn) -> dict:
    """The database answers and a worker was seen in the last minute."""
    row: Any = conn.execute("SELECT max(seen_at) > now() - interval '1 minute' AS worker FROM ops.worker_heartbeat").fetchone()
    if not row["worker"]:
        raise Problem(503, "worker_missing", "Not ready", "No worker has reported in the last minute")
    return {"status": "ready"}


@router.get("/public/v1/rules", tags=["Demo"])
def rules(conn: Conn) -> dict:
    """Outcomes, teams and settings, so pages never keep their own copy."""
    return {
        "outcomes": conn.execute("SELECT code, family, label, resident_text, next_step, needs_note FROM ref.outcome ORDER BY sort_order").fetchall(),
        "divisions": conn.execute("SELECT code, name FROM ref.division ORDER BY name").fetchall(),
        "settings": conn.execute("SELECT name, value, note FROM ref.setting ORDER BY name").fetchall()}


class DemoStart(BaseModel):
    scenario: Scenario


@router.post("/public/v1/demo-runs", status_code=201, tags=["Demo"], dependencies=[Depends(limit(12, 60))])
def start_demo(body: DemoStart, s: Config) -> dict:
    """Ask the simulators to play one scenario. Everything after that is the real service."""
    if not s.demo_mode:
        raise Problem(404, "demo_off", "Not available", "The demonstration is switched off here")
    run_id = str(uuid.uuid4())
    try:
        r = httpx.post(f"{s.simulator_url}/control/scenarios", json={"scenario": body.scenario, "run_id": run_id}, timeout=s.http_timeout)
        r.raise_for_status()
    except httpx.HTTPError as e:
        logger.error("simulator unavailable", extra={"detail": str(e)[:200]})
        raise Problem(503, "simulator_unavailable", "Try again soon", "The simulated systems are not answering", retry_after=10) from e
    return {"run_id": run_id, "scenario": body.scenario}


@router.get("/public/v1/demo-runs/{run_id}", tags=["Demo"], dependencies=[Depends(limit(240, 60))])
def read_demo(run_id: str, conn: Conn) -> dict:
    """The three views of a demonstration run, built from what the service has saved so far."""
    if not re.fullmatch(r"[0-9a-f-]{36}", run_id):
        raise Problem(404, "run_not_found", "No such run", "Start a new demonstration")
    rows: Any = conn.execute("SELECT reference, scenario FROM core.request WHERE demo_run = %s ORDER BY created_at, reference", (run_id,)).fetchall()
    requests = []
    for row in rows:
        found = views.find(conn, row["reference"])
        assert found
        requests.append(views.three_views(conn, found))
    waiting: Any = conn.execute("""SELECT count(*) AS n FROM msg.outbox o JOIN core.request r ON r.id = o.request_id
        WHERE r.demo_run = %s AND o.state = 'PENDING'""", (run_id,)).fetchone()
    expected = 2 if rows and rows[0]["scenario"] == "duplicate" else 1
    done = len(requests) >= expected and all(r["status"] == "CLOSED" for r in requests) and waiting["n"] == 0
    return {"run_id": run_id, "scenario": rows[0]["scenario"] if rows else None, "finished": done, "requests": requests}


class PageCount(BaseModel):
    event: Literal["VISIT", "DEMO_STARTED", "DEMO_FINISHED", "VIEW_RESIDENT", "VIEW_PROCESS", "VIEW_SYSTEM"]


@router.post("/public/v1/page-counts", status_code=204, tags=["Demo"], dependencies=[Depends(limit(60, 60))])
def count(body: PageCount, p: Pool) -> None:
    """Add one to today's count. Stores no address, cookie or device detail."""
    with transaction(p) as conn:
        conn.execute("""INSERT INTO product.page_count (day, event, n) VALUES (current_date, %s, 1)
            ON CONFLICT (day, event) DO UPDATE SET n = product.page_count.n + 1""", (body.event,))


@router.get("/public/v1/open-data/{city}", tags=["Open data"])
def open_data(city: Literal["toronto", "vancouver"], conn: Conn,
              top: Annotated[int, Field(ge=1, le=50)] = 15) -> dict:
    """Counts by status, reason, team and type from the newest loaded file. Real public data."""
    load: Any = conn.execute("""SELECT id, city, file_name, sha256, row_count, rejected, provenance FROM opendata.load
        WHERE city = %s ORDER BY loaded_at DESC LIMIT 1""", (city.capitalize(),)).fetchone()
    if not load:
        raise Problem(404, "not_loaded", "No data loaded", f"Run: civicloop load-open-data {city}")

    def grouped(column: str, n: int) -> list:
        return conn.execute(f"""SELECT {column} AS name, sum(requests)::int AS requests,
                coalesce(sum(requests) FILTER (WHERE status = 'Cancelled'), 0)::int AS cancelled
            FROM opendata.outcome_count WHERE load_id = %s GROUP BY 1 ORDER BY 2 DESC LIMIT %s""",  # noqa: S608
                            (load["id"], n)).fetchall()  # type: ignore[call-overload]
    return {"source": {k: v for k, v in load.items() if k != "id"}, "by_status": grouped("status", 20),
            "by_reason": grouped("closure_reason", 20), "by_division": grouped("division", 20),
            "by_type": grouped("request_type", top)}
