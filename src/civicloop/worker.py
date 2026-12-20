"""The background program: sends messages, checks health and compares systems."""

import os
import pathlib
import signal
import socket
import tempfile
import threading
import time

from psycopg_pool import ConnectionPool

from . import log, outbox, reconcile
from .clients import DeliveryError, OAuthClient, SalesforceClient, ServiceNowClient
from .config import Settings
from .db import transaction

logger = log.get("civicloop.worker")


def make_clients(s: Settings) -> dict[str, OAuthClient]:
    """One client for each system, plus DEMO_ clients when the demo has its own simulators."""
    clients: dict[str, OAuthClient] = {"CRM": SalesforceClient(s.crm, s.http_timeout, s.salesforce_api_version),
                                       "WORK": ServiceNowClient(s.work, s.http_timeout, s.servicenow_table)}
    if s.demo_crm:
        clients["DEMO_CRM"] = SalesforceClient(s.demo_crm, s.http_timeout, s.salesforce_api_version)
    if s.demo_work:
        clients["DEMO_WORK"] = ServiceNowClient(s.demo_work, s.http_timeout, s.servicenow_table)
    return clients


def heartbeat(pool: ConnectionPool, worker_id: str) -> None:
    with transaction(pool) as conn:
        conn.execute("""INSERT INTO ops.worker_heartbeat VALUES (%s, now())
            ON CONFLICT (worker_id) DO UPDATE SET seen_at = now()""", (worker_id,))
    (pathlib.Path(tempfile.gettempdir()) / "worker-alive").touch()   # read by the container's health check


def check_health(pool: ConnectionPool, clients: dict[str, OAuthClient]) -> None:
    """One cheap signed call to each system, stored so the dashboard can show uptime."""
    probes = {"Database": lambda: None,
              "Salesforce": clients["CRM"].ping,
              "ServiceNow": clients["WORK"].ping}
    for component, probe in probes.items():
        start, detail, ok = time.perf_counter(), None, True
        try:
            if component == "Database":
                with pool.connection() as conn:
                    conn.execute("SELECT 1")
            else:
                probe()
        except (DeliveryError, OSError) as e:
            ok, detail = False, str(e)[:200]
        with transaction(pool) as conn:
            conn.execute("INSERT INTO ops.health_check (component, healthy, latency_ms, detail) VALUES (%s, %s, %s, %s)",
                         (component, ok, round((time.perf_counter() - start) * 1000), detail))
        if not ok:
            logger.error("health check failed", extra={"component": component, "detail": detail})


def run(pool: ConnectionPool, s: Settings, stop: threading.Event | None = None, threads: int = 3,
        health_seconds: float = 60, reconcile_seconds: float = 900) -> None:
    stop = stop or threading.Event()
    if threading.current_thread() is threading.main_thread():
        for sig in (signal.SIGTERM, signal.SIGINT):
            signal.signal(sig, lambda *_: stop.set())
    clients = make_clients(s)
    worker_id = f"{socket.gethostname()}-{os.getpid()}"

    def send_loop() -> None:
        while not stop.is_set():
            try:
                if not outbox.send_next(pool, clients, s):
                    stop.wait(0.25)
            except Exception:  # noqa: BLE001 - the database may be restarting; keep trying
                logger.exception("send loop failed")
                stop.wait(2)

    def every(seconds: float, name: str, job) -> None:  # type: ignore[no-untyped-def]
        while not stop.is_set():
            try:
                job()
            except Exception:  # noqa: BLE001
                logger.exception("job failed", extra={"job": name})
            stop.wait(seconds)

    def reconcile_job() -> None:
        try:
            reconcile.run(pool, clients)
        except DeliveryError as e:
            logger.warning("could not compare systems", extra={"detail": str(e)})

    jobs = [threading.Thread(target=send_loop, name=f"send-{i}") for i in range(threads)]
    jobs += [threading.Thread(target=every, args=(10, "heartbeat", lambda: heartbeat(pool, worker_id))),
             threading.Thread(target=every, args=(health_seconds, "health", lambda: check_health(pool, clients))),
             threading.Thread(target=every, args=(reconcile_seconds, "reconcile", reconcile_job))]
    logger.info("worker started", extra={"worker_id": worker_id, "threads": threads})
    for t in jobs:
        t.start()
    while not stop.wait(1):
        pass
    for t in jobs:
        t.join(timeout=s.http_timeout + 5)
    for client in clients.values():
        client.close()
    logger.info("worker stopped", extra={"worker_id": worker_id})
