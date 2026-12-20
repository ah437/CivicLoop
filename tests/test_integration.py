"""Whole journeys over real sockets: simulators, API, database and worker together."""

import uuid

import httpx
import pytest

from civicloop import outbox as sender
from civicloop import reconcile
from civicloop.clients import CallResult, DeliveryError, SalesforceClient, ServiceNowClient
from civicloop.db import make_pool
from civicloop.worker import check_health, make_clients


def state(api, key: str = "") -> dict:  # type: ignore[no-untyped-def]
    return api.db.execute("""SELECT count(*) FILTER (WHERE state = 'PENDING') AS waiting,
        count(*) FILTER (WHERE state = 'PARKED') AS parked, count(*) FILTER (WHERE state = 'SENT') AS sent FROM msg.outbox""").fetchone()


def quiet(api) -> bool:  # type: ignore[no-untyped-def]
    s = state(api)
    return s["waiting"] == 0 and s["sent"] + s["parked"] > 0


@pytest.mark.req("FR-01", "FR-02", "FR-03", "FR-11")
@pytest.mark.parametrize(("scenario", "headline", "outcome"), [
    ("completed", "Done", "WORK_DONE"), ("duplicate", "Done", "WORK_DONE"), ("wrong-division", "Done", "WORK_DONE"),
    ("cancelled", "Closed. The work was not done", "NOT_FOUND"), ("system-down", "Done", "WORK_DONE")])
def test_every_scenario_finishes_and_all_systems_agree(api, worker, eventually, scenario, headline, outcome) -> None:
    run = api.http.post("/public/v1/demo-runs", json={"scenario": scenario}).json()["run_id"]
    seen = eventually(lambda: (r := api.http.get(f"/public/v1/demo-runs/{run}").json())["finished"] and r)
    for r in seen["requests"]:
        assert r["resident"]["headline"] == headline
        case = next(c for c in api.world.records.store.all("case") if c["CivicLoop_Reference__c"] == r["reference"])
        assert (case["Status"], case["CivicLoop_Outcome__c"]) == ("Closed", outcome)
    last = seen["requests"][-1]
    steps = [s["step"] for s in last["process"]["steps"]]
    messages = last["system"]["messages"]
    if scenario == "completed":
        eventually(lambda: api.db.execute("SELECT max(repeats) AS n FROM msg.inbox").fetchone()["n"] == 1)
    if scenario == "duplicate":
        assert len(seen["requests"]) == 2 and last["process"]["linked_to"] == seen["requests"][0]["reference"]
        assert len(api.world.records.store.all("order")) == 1
    if scenario == "wrong-division":
        assert "Moved to another team" in steps and last["process"]["handovers"] == 1
        eventually(lambda: api.db.execute("SELECT count(*) AS n FROM core.event WHERE NOT applied").fetchone()["n"] == 1)
    if scenario == "system-down":
        tries = [m["result"] for m in messages if m["message"] == "create_order"]
        assert tries == ["RETRY"] * 3 + ["SENT"]
        assert len(api.world.records.store.all("order")) == 1


@pytest.fixture
def one(api):  # type: ignore[no-untyped-def]
    """A sender the test moves by hand, one message at a time."""
    pool = make_pool(api.world.settings.database_url)
    clients = make_clients(api.world.settings)
    crm, work = clients["CRM"], clients["WORK"]

    def step(times: int = 1) -> None:
        for _ in range(times):
            api.db.execute("UPDATE msg.outbox SET next_attempt_at = now() WHERE state = 'PENDING'")
            sender.send_next(pool, clients, api.world.settings)

    api.step, api.pool, api.clients = step, pool, clients
    # Use a real simulated case, so the CRM side accepts our updates.
    yield api
    crm.close()
    work.close()
    pool.close()


def open_case(api, eventually, place: str) -> str:  # type: ignore[no-untyped-def]
    httpx.post(f"{api.world.sim}/control/cases", json={"request_type": "BIN_NOT_COLLECTED", "location": place}).raise_for_status()
    row = eventually(lambda: api.db.execute("SELECT reference FROM core.request WHERE location_key = %s", (place,)).fetchone())
    return row["reference"]


def last_attempt(api) -> dict:  # type: ignore[no-untyped-def]
    return api.db.execute("SELECT * FROM msg.delivery_attempt ORDER BY id DESC LIMIT 1").fetchone()


@pytest.mark.req("NFR-01")
def test_lost_reply_does_not_create_a_second_order(one, eventually) -> None:
    open_case(one, eventually, "Lost Reply Rd")
    one.world.records.faults.add("WORK", "lose_reply", calls=1, match="Lost Reply Rd")
    one.step(4)
    results = one.db.execute("""SELECT a.result FROM msg.delivery_attempt a JOIN msg.outbox o ON o.id = a.outbox_id
        WHERE operation = 'create_order' ORDER BY a.id""").fetchall()
    assert [r["result"] for r in results] == ["RETRY", "SENT"]
    [order] = one.world.records.store.all("order")
    assert order["assignment_group"] == "CivicLoop Solid Waste"


@pytest.mark.req("NFR-02")
@pytest.mark.parametrize(("fault", "kind"), [("down", "UNAVAILABLE"), ("busy", "BUSY")])
def test_temporary_failures_are_tried_again(one, eventually, fault: str, kind: str) -> None:
    open_case(one, eventually, "Busy Rd")
    one.clients["WORK"]._access_token()
    one.world.records.faults.add("WORK", fault, calls=1)
    one.step()
    assert (last_attempt(one)["result"], last_attempt(one)["error_kind"]) == ("RETRY", kind)
    one.step(3)
    assert state(one)["waiting"] == 0


@pytest.mark.req("NFR-02")
def test_expired_token_is_renewed_without_a_failed_attempt(one, eventually) -> None:
    open_case(one, eventually, "Token Rd")
    one.clients["WORK"]._access_token()
    one.world.records.faults.add("WORK", "reject_token", calls=1)
    one.step()
    assert last_attempt(one)["result"] == "SENT"


@pytest.mark.req("NFR-02", "FR-12")
def test_wrong_secret_parks_at_once_and_replay_recovers(one, eventually, operator, viewer) -> None:
    open_case(one, eventually, "Secret Rd")
    good = one.world.records.credentials["WORK"]
    one.world.records.credentials["WORK"] = (good[0], "a-different-secret")
    try:
        one.step(2)
        [p] = operator.get("/console/v1/parked").json()
        assert p["last_error"].startswith("SIGN_IN") and p["attempts"] == 1
        assert viewer.post(f"/console/v1/parked/{p['id']}/replay").status_code == 403
    finally:
        one.world.records.credentials["WORK"] = good
    assert operator.post(f"/console/v1/parked/{p['id']}/replay").status_code == 200
    one.step(3)
    assert state(one) == {"waiting": 0, "parked": 0, "sent": 3}
    assert "message.replayed" in [a["action"] for a in operator.get("/console/v1/audit").json()]


@pytest.mark.req("NFR-02")
def test_stops_after_the_last_attempt(one, eventually) -> None:
    open_case(one, eventually, "Long Outage Rd")
    one.world.records.faults.add("WORK", "down", calls=50)
    one.step(12)
    row = one.db.execute("SELECT state, attempts FROM msg.outbox WHERE target = 'WORK'").fetchone()
    assert row == {"state": "PARKED", "attempts": 6}


@pytest.mark.req("NFR-01")
def test_renamed_field_is_caught_and_no_wrong_order_is_adopted(one, eventually) -> None:
    open_case(one, eventually, "First Rd")
    one.step(3)
    open_case(one, eventually, "Second Rd")
    one.world.records.faults.add("WORK", "rename_field", calls=1, match="correlation_id=")
    one.step(2)
    row = one.db.execute("SELECT state, last_error FROM msg.outbox WHERE target = 'WORK' ORDER BY id DESC LIMIT 1").fetchone()
    assert row["state"] == "PARKED" and "CONTRACT" in row["last_error"]
    assert one.db.execute("SELECT count(*) AS n FROM core.work_order WHERE external_id IS NOT NULL").fetchone()["n"] == 1


@pytest.mark.req("FR-12")
def test_parked_message_holds_later_ones_until_skipped(one, eventually, operator) -> None:
    ref = open_case(one, eventually, "Order Rd")
    one.world.records.faults.add("CRM", "rename_field", calls=1)
    one.step(3)     # order created; the first CRM update parks; the next CRM update must wait behind it
    [p] = operator.get("/console/v1/parked").json()
    assert p["target"] == "CRM" and p["behind"] == 1
    one.step(3)
    assert state(one)["waiting"] == 1
    assert operator.post(f"/console/v1/parked/{p['id']}/skip", json={"reason": "no"}).status_code == 422
    assert operator.post(f"/console/v1/parked/{p['id']}/skip", json={"reason": "A newer update follows"}).status_code == 200
    one.step()
    [case] = one.world.records.store.all("case")
    assert (case["Status"], case["CivicLoop_Reference__c"]) == ("Assigned", ref)


@pytest.mark.req("FR-13")
def test_reconciliation_tells_faults_from_messages_in_flight(one, eventually) -> None:
    open_case(one, eventually, "Match Rd")
    missing = reconcile.run(one.pool, one.clients)
    assert missing["WORK"]["in_flight"] == 1 and missing["WORK"]["differences"] == []
    one.step(3)
    one.db.execute("UPDATE msg.outbox SET sent_at = sent_at - interval '10 minutes'")
    good = reconcile.run(one.pool, one.clients)
    assert [good[s]["matched"] for s in ("CRM", "WORK")] == [1, 1]
    [order] = one.world.records.store.all("order")
    one.world.records.store.put("order", order["sys_id"], order | {"state": "3"})
    [case] = one.world.records.store.all("case")
    one.world.records.store.put("case", case["Id"], case | {"Status": "Closed"})
    bad = reconcile.run(one.pool, one.clients)
    assert [bad[s]["differences"][0]["problem"] for s in ("CRM", "WORK")] == ["fields differ", "fields differ"]


@pytest.mark.req("NFR-07")
def test_health_checks_are_saved(one) -> None:
    one.world.records.faults.add("CRM", "down", seconds=5)
    check_health(one.pool, one.clients)
    rows = {r["component"]: r["healthy"] for r in one.db.execute("SELECT * FROM ops.health_check")}
    assert rows == {"Database": True, "Salesforce": False, "ServiceNow": True}


@pytest.mark.req("NFR-07")
def test_one_trace_number_reaches_both_systems_and_the_log_view(api, worker, eventually, operator) -> None:
    run = str(uuid.uuid4())
    httpx.post(f"{api.world.sim}/control/scenarios", json={"scenario": "completed", "run_id": run})
    seen = eventually(lambda: (r := api.http.get(f"/public/v1/demo-runs/{run}").json())["finished"] and r)
    trace = seen["requests"][0]["trace_id"]
    assert api.world.records.store.all("order")[0]["u_trace_id"] == trace
    assert operator.get("/console/v1/search", params={"q": trace}).json()[0]["reference"] == seen["requests"][0]["reference"]


@pytest.mark.req("NFR-02")
@pytest.mark.parametrize(("error", "kind"), [(httpx.ConnectTimeout("t"), "TIMEOUT"), (httpx.ConnectError("c"), "NETWORK")])
def test_network_errors_can_be_retried(api, error: Exception, kind: str) -> None:
    def fail(_: httpx.Request) -> httpx.Response:
        raise error

    for client in (SalesforceClient(api.world.settings.crm, 1, transport=httpx.MockTransport(fail)),
                   ServiceNowClient(api.world.settings.work, 1, transport=httpx.MockTransport(fail))):
        with pytest.raises(DeliveryError) as e:
            client.snapshot()
        assert (e.value.kind, e.value.retry) == (kind, True)


@pytest.mark.req("NFR-02")
@pytest.mark.parametrize(("status", "code"), [(400, "UNABLE_TO_LOCK_ROW"), (403, "REQUEST_LIMIT_EXCEEDED")])
def test_salesforce_errors_that_pass_are_tried_again(api, status: int, code: str) -> None:
    """Salesforce answers 400 and 403 for two problems that go away. Stopping on them would need a person for nothing."""
    def answer(r: httpx.Request) -> httpx.Response:
        if r.url.path.endswith("/token"):
            return httpx.Response(200, json={"access_token": "t"})
        return httpx.Response(status, json=[{"errorCode": code, "message": "busy"}])

    client = SalesforceClient(api.world.settings.crm, 1, transport=httpx.MockTransport(answer))
    with pytest.raises(DeliveryError) as e:
        client.ping()
    assert (e.value.kind, e.value.retry) == ("BUSY", True)


@pytest.mark.req("NFR-05")
def test_demo_stays_on_the_simulators_when_a_real_product_is_connected(one, eventually) -> None:
    """The demo's updates must never reach the real org, and a real case must never go to the simulator."""
    reached: list[str] = []

    class Spy:
        def __init__(self, name: str):
            self.name = name

        def deliver(self, operation: str, p: dict) -> CallResult:
            reached.append(f"{self.name}:{p['reference']}")
            return CallResult(200, "x")

    targets = {name: Spy(name) for name in ("CRM", "DEMO_CRM", "WORK", "DEMO_WORK")}
    real = open_case(one, eventually, "1 Real Case Road")
    httpx.post(f"{one.world.sim}/control/scenarios", json={"scenario": "completed", "run_id": str(uuid.uuid4())}).raise_for_status()
    demo = eventually(lambda: one.db.execute("SELECT reference FROM core.request WHERE demo_run IS NOT NULL").fetchone())["reference"]
    while sender.send_next(one.pool, targets, one.world.settings):
        pass
    assert {r for r in reached if real in r} == {f"CRM:{real}", f"WORK:{real}"}
    assert {r for r in reached if demo in r} == {f"DEMO_CRM:{demo}", f"DEMO_WORK:{demo}"}
