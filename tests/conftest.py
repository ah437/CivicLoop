"""Shared test setup. Needs PostgreSQL; set TEST_DATABASE_URL to an admin connection.

Tests that cross the network run the real API, the real worker and the simulators,
talking over real sockets. The API signs in to the database with its own limited role.
"""

import contextlib
import itertools
import os
import socket
import threading
import time
import uuid
from collections.abc import Callable, Iterator
from types import SimpleNamespace
from typing import Any

import httpx
import psycopg
import pytest
import uvicorn
from psycopg.rows import dict_row

ADMIN = os.environ.get("TEST_DATABASE_URL", "postgresql://postgres:postgres@127.0.0.1:5432/postgres")
SECRETS = {"APP_DB_PASSWORD": "test-app-password", "REPORT_DB_PASSWORD": "test-report-password",
           "SIM_CRM_EVENT_SECRET": "test-crm-event-secret", "SIM_WORK_EVENT_SECRET": "test-work-event-secret",
           "CRM_CLIENT_SECRET": "test-crm-client-secret", "WORK_CLIENT_SECRET": "test-work-client-secret",
           "CONSOLE_PASSWORD": "test-console-password", "CONSOLE_USER": "sam"}


def _with(url: str, *, db: str, user: str | None = None, password: str | None = None) -> str:
    parts = psycopg.conninfo.conninfo_to_dict(url)
    parts["dbname"] = db
    if user:
        parts |= {"user": user, "password": password}
    return f"postgresql://{parts['user']}:{parts.get('password', '')}@{parts['host']}:{parts['port']}/{db}"


@pytest.fixture(scope="session")
def urls() -> Iterator[SimpleNamespace]:
    from civicloop.cli import save_client, save_operator, setup
    name = f"civicloop_test_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(ADMIN, autocommit=True) as c:
        c.execute(f"CREATE DATABASE {name}")
    admin = _with(ADMIN, db=name)
    os.environ |= SECRETS
    setup(admin, SECRETS)
    with psycopg.connect(admin) as c:
        save_client(c, "reader", "Reads only", ["requests:read", "metrics:read"], "test-reader-secret")
        save_operator(c, "vera", "viewer", "test-viewer-password")
    yield SimpleNamespace(admin=admin, app=_with(ADMIN, db=name, user="civicloop_app", password=SECRETS["APP_DB_PASSWORD"]),
                          report=_with(ADMIN, db=name, user="civicloop_report", password=SECRETS["REPORT_DB_PASSWORD"]))
    with psycopg.connect(ADMIN, autocommit=True) as c:
        c.execute(f"DROP DATABASE {name} WITH (FORCE)")


@pytest.fixture
def db(urls: SimpleNamespace) -> Iterator[psycopg.Connection]:
    """An admin connection to an empty set of requests and messages."""
    with psycopg.connect(urls.admin, autocommit=True, row_factory=dict_row) as c:
        c.execute("""TRUNCATE core.request, core.work_order, core.event, msg.inbox, msg.outbox, msg.delivery_attempt,
            msg.reconciliation, sec.audit, ops.health_check, ops.worker_heartbeat, product.page_count RESTART IDENTITY CASCADE""")
        c.execute("UPDATE sec.operator SET failed_attempts = 0, locked_until = NULL, active = true")
        c.execute("UPDATE sec.api_client SET active = true")
        yield c


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextlib.contextmanager
def serve(app: Any, port: int) -> Iterator[str]:
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", log_config=None))
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    while not server.started:
        time.sleep(0.02)
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        t.join(10)


@pytest.fixture(scope="session")
def world(urls: SimpleNamespace, tmp_path_factory: pytest.TempPathFactory) -> Iterator[SimpleNamespace]:
    """The API and both simulators, running."""
    from civicloop import config, log
    from civicloop.api import deps
    from civicloop.api.app import create_app
    from simulators.app import create_app as create_simulators
    api_port, sim_port = free_port(), free_port()
    os.environ |= {
        "DATABASE_URL": urls.app, "SIGNING_KEY": "test-signing-key-that-is-long-enough-0123456789",
        "CRM_BASE_URL": f"http://127.0.0.1:{sim_port}/salesforce", "WORK_BASE_URL": f"http://127.0.0.1:{sim_port}/servicenow",
        "SIMULATOR_URL": f"http://127.0.0.1:{sim_port}", "CIVICLOOP_URL": f"http://127.0.0.1:{api_port}",
        "DEMO_MODE": "true", "SECURE_COOKIES": "false", "HTTP_TIMEOUT_SECONDS": "3", "RETRY_BASE_MS": "40",
        "RETRY_CAP_SECONDS": "1", "WEB_DIR": "web"}
    settings = config.load()
    sim_app = create_simulators(store_path=str(tmp_path_factory.mktemp("sim") / "sim.db"), step=0.05)
    with serve(sim_app, sim_port) as sim, serve(create_app(settings), api_port) as api:
        log.get("").setLevel("ERROR")
        yield SimpleNamespace(api=api, sim=sim, settings=settings, records=sim_app.state.world, deps=deps)


@pytest.fixture
def api(world: SimpleNamespace, db: psycopg.Connection) -> Iterator[SimpleNamespace]:
    """A client for each kind of caller, with empty data and no faults."""
    world.records.faults.clear()
    world.records.store.clear()
    http = httpx.Client(base_url=world.api, timeout=10)

    def token(client_id: str, secret: str) -> dict[str, str]:
        r = http.post("/oauth/token", data={"grant_type": "client_credentials", "client_id": client_id, "client_secret": secret})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    with http:
        yield SimpleNamespace(http=http, crm=token("crm-simulator", SECRETS["SIM_CRM_EVENT_SECRET"]),
                              work=token("work-simulator", SECRETS["SIM_WORK_EVENT_SECRET"]),
                              reader=token("reader", "test-reader-secret"), world=world, db=db)


@pytest.fixture(autouse=True)
def no_rate_limit(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """All tests share one address, so limits are tested on their own."""
    if "rate_limit" not in request.node.name:
        from civicloop.api.deps import RateLimit
        monkeypatch.setattr(RateLimit, "check", lambda self, key: None)


@pytest.fixture
def worker(api: SimpleNamespace) -> Iterator[None]:
    from civicloop import worker as w
    from civicloop.db import make_pool
    pool, stop = make_pool(api.world.settings.database_url), threading.Event()
    t = threading.Thread(target=w.run, args=(pool, api.world.settings, stop), kwargs={"threads": 4})
    t.start()
    yield
    stop.set()
    t.join(20)
    pool.close()


_numbers = itertools.count(1)


@pytest.fixture
def play(api: SimpleNamespace) -> SimpleNamespace:
    """Send events straight to the API, as the outside systems would."""
    from datetime import UTC, datetime

    def stamp() -> str:
        return datetime.now(UTC).isoformat()

    def case(place: str | None = None, kind: str = "BIN_NOT_COLLECTED", **extra: Any) -> tuple[str, str]:
        n = next(_numbers)
        case_id = f"500SM{n:013d}"
        r = api.http.post("/v1/events/cases", headers=api.crm, json={
            "event": "case.created", "message_id": f"crm-{n:08d}", "occurred_at": stamp(), "case_id": case_id,
            "request_type": kind, "location_key": place or f"{n} Test Street", **extra})
        assert r.status_code == 200, r.text
        return r.json()["reference"], case_id

    def withdraw(case_id: str) -> httpx.Response:
        return api.http.post("/v1/events/cases", headers=api.crm, json={
            "event": "case.withdrawn", "message_id": f"crm-{next(_numbers):08d}", "occurred_at": stamp(), "case_id": case_id})

    def order(key: str, event: str, sequence: int, message_id: str | None = None, **extra: Any) -> httpx.Response:
        return api.http.post("/v1/events/work-orders", headers=api.work, json={
            "event": f"order.{event}", "message_id": message_id or f"work-{next(_numbers):08d}", "occurred_at": stamp(),
            "correlation_id": key, "sequence": sequence, **extra})

    def request(reference: str) -> dict[str, Any]:
        return api.db.execute("SELECT * FROM core.request WHERE reference = %s", (reference,)).fetchone()

    return SimpleNamespace(case=case, withdraw=withdraw, order=order, request=request)


@pytest.fixture
def eventually() -> Callable:
    def wait(check: Callable[[], Any], seconds: float = 15) -> Any:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if value := check():
                return value
            time.sleep(0.05)
        raise AssertionError(f"nothing after {seconds} s; last value: {check()!r}")

    return wait


def _console(api: SimpleNamespace, name: str, password: str) -> httpx.Client:
    c = httpx.Client(base_url=api.world.api, headers={"X-CivicLoop-Request": "1"}, timeout=10)
    assert c.post("/console/v1/session", json={"username": name, "password": password}).status_code == 200
    return c


@pytest.fixture
def operator(api: SimpleNamespace) -> Iterator[httpx.Client]:
    c = _console(api, "sam", SECRETS["CONSOLE_PASSWORD"])
    yield c
    c.close()


@pytest.fixture
def viewer(api: SimpleNamespace) -> Iterator[httpx.Client]:
    c = _console(api, "vera", "test-viewer-password")
    yield c
    c.close()
