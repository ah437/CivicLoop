"""The main promise, tested hard: no update lost, none applied twice.

2,000 invented cases go through the real rules, database, sender and HTTP clients.
On the way in, messages arrive out of order and some arrive twice. On the way out,
3 in 10 calls fail, half of them AFTER the other system saved the work. The same
messages also go through a simple design, to show what the extra parts are for.
"""

import json
import random
import re
import secrets
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace

import httpx
import pytest

from civicloop import outbox, service
from civicloop.clients import SalesforceClient, ServiceNowClient
from civicloop.db import make_pool, transaction

CASES = 2000


class Outside:
    """Both outside systems in memory, behind the real HTTP clients."""

    def __init__(self, seed: int):
        self.rng, self.lock = random.Random(seed), threading.Lock()
        self.orders: dict[str, dict] = {}
        self.cases: dict[str, dict] = {}
        self.calls = Counter[str]()

    def __call__(self, r: httpx.Request) -> httpx.Response:
        if "oauth" in r.url.path:
            return httpx.Response(200, json={"access_token": "t", "expires_in": 1800})
        with self.lock:
            self.calls["all"] += 1
            luck = self.rng.random()
            if luck < 0.15:
                self.calls["failed"] += 1
                raise httpx.ConnectTimeout("never arrived")
            answer = self.work(r)
            if luck < 0.30:
                self.calls["failed"] += 1
                raise httpx.ReadTimeout("saved, but the reply was lost")
            return answer

    def work(self, r: httpx.Request) -> httpx.Response:
        if "/sobjects/Case/" in r.url.path:
            self.cases[r.url.path.rsplit("/", 1)[1]] = json.loads(r.content)
            return httpx.Response(204)
        if r.method == "GET":
            key = re.sub("^correlation_id=", "", r.url.params["sysparm_query"])
            return httpx.Response(200, json={"result": [o for o in self.orders.values() if o["correlation_id"] == key][:1]})
        if r.method == "POST":
            row = json.loads(r.content) | {"sys_id": secrets.token_hex(8), "state": "1"}
            self.orders[row["sys_id"]] = row
            return httpx.Response(201, json={"result": row})
        row = self.orders[r.url.path.rsplit("/", 1)[1]]
        row |= json.loads(r.content)
        return httpx.Response(200, json={"result": row})


@dataclass
class Case:
    n: int
    path: str
    outcome: str
    parent: int | None = None
    reference: str = ""
    events: list[dict] = field(default_factory=list)

    @property
    def case_id(self) -> str:
        return f"500SM{self.n:013d}"


def invent(rng: random.Random) -> list[Case]:
    out: list[Case] = []
    for n in range(CASES):
        path = rng.choices(["STRAIGHT", "DUPLICATE", "WRONG_DIVISION", "CANCELLED"], [0.72, 0.10, 0.08, 0.10])[0]
        parents = [c for c in out[-50:] if c.path != "DUPLICATE"]
        if path == "DUPLICATE" and parents:
            parent = rng.choice(parents)
            out.append(Case(n, path, parent.outcome, parent.n))
        else:
            out.append(Case(n, "STRAIGHT" if path == "DUPLICATE" else path, "NOT_FOUND" if path == "CANCELLED" else "WORK_DONE"))
    return out


def crew(c: Case) -> list[tuple[int, dict]]:
    """Messages in the order the crew acted: (which work order, message)."""
    end = ({"event": "order.cancelled"} if c.path == "CANCELLED" else {"event": "order.completed"}) | {"outcome_code": c.outcome}
    normal = [{"event": "order.accepted"}, {"event": "order.started"}, end]
    if c.path != "WRONG_DIVISION":
        return [(1, e) for e in normal]
    return [(1, {"event": "order.accepted"}), (1, {"event": "order.wrong_division", "target_division": "WATER", "reason": "Not ours"}),
            *((2, e) for e in normal)]


def arrivals(c: Case, rng: random.Random) -> list[dict]:
    """The same messages as they arrive: some twice, and out of order within one work order."""
    made: list[tuple[float, dict]] = []
    sequence = Counter[int]()
    for i, (order, e) in enumerate(crew(c)):
        sequence[order] += 1
        m = e | {"correlation_id": f"{c.reference}-{order}", "sequence": sequence[order], "message_id": f"{c.n}-{order}-{sequence[order]}",
                 "occurred_at": "2026-12-20T10:00:00Z"}
        for _ in range(2 if rng.random() < 0.2 else 1):
            made.append((i + rng.random() * 3 + order * 10, m))   # the second order only exists after the first is replaced
    return [m for _, m in sorted(made, key=lambda x: x[0])]


def simple_design(cases: list[Case], seed: int) -> tuple[int, int]:
    """What most first versions do: apply whatever arrives, and send again after any error."""
    rng, wrong, orders = random.Random(seed), 0, 0
    for c in cases:
        if c.path == "DUPLICATE":
            continue
        status = {"order.accepted": "ASSIGNED", "order.started": "IN_PROGRESS", "order.wrong_division": "ASSIGNED",
                  "order.completed": "CLOSED", "order.cancelled": "CLOSED"}
        wrong += status[c.events[-1]["event"]] != "CLOSED"
        while True:                                  # create the work order until a reply comes back
            luck = rng.random()
            orders += luck >= 0.15
            if luck >= 0.30:
                break
    return wrong, orders - sum(c.path != "DUPLICATE" for c in cases)


@pytest.mark.slow
@pytest.mark.req("NFR-01", "NFR-02")
@pytest.mark.parametrize("seed", [311, 1, 2])
def test_nothing_lost_and_nothing_doubled(db, world, urls, seed: int, capsys) -> None:
    rng, outside = random.Random(seed), Outside(seed)
    cases = invent(rng)
    settings = replace(world.settings, retry_base_seconds=0.002, retry_cap_seconds=0.01)
    pool = make_pool(urls.app, 12)
    net = httpx.MockTransport(outside)
    targets = {"CRM": SalesforceClient(settings.crm, 1, transport=net), "WORK": ServiceNowClient(settings.work, 1, transport=net)}
    threads = ThreadPoolExecutor(8)

    def drain(_: int) -> None:
        while outbox.send_next(pool, targets, settings) or db_waiting():
            pass

    def db_waiting() -> bool:
        with pool.connection() as c:
            return c.execute("SELECT 1 FROM msg.outbox WHERE state = 'PENDING' LIMIT 1").fetchone() is not None and not stuck()

    def stuck() -> bool:
        """Everything still waiting is behind a parked message."""
        with pool.connection() as c:
            return not c.execute("""SELECT 1 FROM msg.outbox o WHERE state = 'PENDING' AND NOT EXISTS (SELECT 1 FROM msg.outbox p
                WHERE p.stream_key = o.stream_key AND p.id < o.id AND p.state = 'PARKED') LIMIT 1""").fetchone()

    def receive(c: Case) -> None:
        for m in c.events:
            with transaction(pool) as conn:
                service.work_event(conn, dict(m))

    for c in cases:     # reports, one after another so a joined report follows its first report
        place = f"Place {c.parent if c.parent is not None else c.n}"
        with transaction(pool) as conn:
            c.reference = service.case_created(conn, {"message_id": f"case-{c.n}", "case_id": c.case_id, "location_key": place,
                                                      "request_type": "BIN_NOT_COLLECTED", "occurred_at": "2026-12-20T10:00:00Z"}).reference or ""
    for c in cases:
        c.events = arrivals(c, rng) if c.path != "DUPLICATE" else []

    list(threads.map(drain, range(4)))
    for f in [threads.submit(receive, c) for c in cases] + [threads.submit(drain, 0) for _ in range(2)]:
        f.result()
    list(threads.map(drain, range(4)))
    parked = db.execute("SELECT count(*) AS n FROM msg.outbox WHERE state = 'PARKED'").fetchone()["n"]
    rounds = 0
    while db.execute("SELECT 1 FROM msg.outbox WHERE state = 'PARKED' LIMIT 1").fetchone():   # the operator's replay button
        for row in db.execute("SELECT id FROM msg.outbox WHERE state = 'PARKED'").fetchall():
            outbox.replay(db, row["id"], "test")
        list(threads.map(drain, range(4)))
        rounds += 1
        assert rounds < 20

    ours = {r["crm_case_id"]: r for r in db.execute("SELECT * FROM core.request")}
    wrong = [c.n for c in cases if (ours[c.case_id]["status"], ours[c.case_id]["outcome_code"]) != ("CLOSED", c.outcome)
             or (c.path == "WRONG_DIVISION" and ours[c.case_id]["division"] != "WATER")
             or (outside.cases[c.case_id]["Status"], outside.cases[c.case_id]["CivicLoop_Outcome__c"]) != ("Closed", c.outcome)]
    expected = sum({"DUPLICATE": 0, "WRONG_DIVISION": 2}.get(c.path, 1) for c in cases)
    applied_twice = db.execute("""SELECT count(*) AS n FROM (SELECT 1 FROM core.event WHERE applied AND message_id IS NOT NULL
        GROUP BY source, message_id HAVING count(*) > 1) x""").fetchone()["n"]
    simple_wrong, simple_extra = simple_design(cases, seed)
    messages = sum(len(c.events) for c in cases)
    with capsys.disabled():
        print(f"\n  seed {seed}: {CASES:,} cases, {messages:,} messages in, {outside.calls['all']:,} calls out "
              f"({outside.calls['failed'] / outside.calls['all']:.0%} failed)"
              f"\n    simple design : {simple_wrong:,} wrong final states, {simple_extra:,} extra work orders"
              f"\n    this service  : {len(wrong):,} wrong final states, {len(outside.orders) - expected:,} extra work orders, "
              f"{parked:,} messages parked and replayed")
    assert (wrong, len(outside.orders) - expected, applied_twice) == ([], 0, 0)
    assert simple_wrong > 100 and simple_extra > 100
    pool.close()
    threads.shutdown()
