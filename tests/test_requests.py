"""Request rules through the real API and database."""

import concurrent.futures

import psycopg
import pytest


def outbox(api, reference: str) -> list[tuple]:  # type: ignore[no-untyped-def]
    return [(r["target"], r["operation"]) for r in api.db.execute("""SELECT o.* FROM msg.outbox o JOIN core.request r
        ON r.id = o.request_id WHERE r.reference = %s ORDER BY o.id""", (reference,))]


@pytest.mark.req("FR-01", "FR-02")
def test_new_report_opens_a_request_and_tells_both_systems(api, play) -> None:
    ref, _ = play.case()
    r = play.request(ref)
    assert (r["status"], r["division"], r["data_class"]) == ("RECEIVED", "SOLID_WASTE", "SIMULATED")
    assert outbox(api, ref) == [("WORK", "create_order"), ("CRM", "update_case")]


@pytest.mark.req("FR-01")
def test_same_case_with_a_new_message_number_is_refused(api, play) -> None:
    _, case_id = play.case()
    r = api.http.post("/v1/events/cases", headers=api.crm, json={
        "event": "case.created", "message_id": "another-number", "occurred_at": "2026-12-20T10:00:00Z", "case_id": case_id,
        "request_type": "BIN_NOT_COLLECTED", "location_key": "somewhere else"})
    assert (r.status_code, r.json()["code"]) == (409, "case_exists")


@pytest.mark.req("FR-07")
def test_a_repeat_gets_the_first_answer_and_changes_nothing(api, play) -> None:
    ref, _ = play.case()
    first = play.order(f"{ref}-1", "started", 1, "same-message").json()
    before = api.db.execute("SELECT count(*) AS n FROM msg.outbox").fetchone()["n"]
    again = play.order(f"{ref}-1", "started", 1, "same-message").json()
    assert first["repeat"] is False and again == first | {"repeat": True}
    assert api.db.execute("SELECT count(*) AS n FROM msg.outbox").fetchone()["n"] == before
    assert api.db.execute("SELECT repeats FROM msg.inbox WHERE message_id = 'same-message'").fetchone()["repeats"] == 1


@pytest.mark.req("FR-07")
def test_the_same_message_arriving_twice_at_once_is_applied_once(api, play) -> None:
    ref, _ = play.case()
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        replies = [f.result() for f in [pool.submit(play.order, f"{ref}-1", "started", 1, "racing-message") for _ in range(8)]]
    assert {r.status_code for r in replies} == {200}
    assert sorted(r.json()["repeat"] for r in replies) == [False] + [True] * 7


@pytest.mark.req("FR-07")
def test_old_messages_are_kept_but_not_applied(api, play) -> None:
    ref, _ = play.case()
    play.order(f"{ref}-1", "completed", 3, outcome_code="WORK_DONE")
    late = play.order(f"{ref}-1", "started", 2).json()
    assert late["result"] == "IGNORED"
    assert play.request(ref)["status"] == "CLOSED"
    assert api.db.execute("SELECT count(*) AS n FROM core.event WHERE NOT applied").fetchone()["n"] == 1


@pytest.mark.req("FR-08")
def test_second_report_of_the_same_problem_is_linked_and_closes_too(api, play) -> None:
    first, _ = play.case("Leak St", "WATER_POOLING")
    second, _ = play.case("Leak St", "WATER_POOLING")
    other_type, _ = play.case("Leak St", "BIN_NOT_COLLECTED")
    assert play.request(second)["status"] == "LINKED" and play.request(other_type)["status"] == "RECEIVED"
    assert outbox(api, second) == [("CRM", "update_case")]   # no second work order
    play.order(f"{first}-1", "completed", 1, outcome_code="ALREADY_FIXED")
    a, b = play.request(first), play.request(second)
    assert a["status"] == b["status"] == "CLOSED" and a["outcome_code"] == b["outcome_code"] == "ALREADY_FIXED"


@pytest.mark.req("FR-08")
def test_reports_outside_the_window_are_not_linked(api, play) -> None:
    play.case("Old St", "WATER_POOLING")
    api.db.execute("UPDATE core.request SET created_at = now() - interval '15 days' WHERE location_key = 'Old St'")
    second, _ = play.case("Old St", "WATER_POOLING")
    assert play.request(second)["duplicate_of"] is None


@pytest.mark.req("FR-08")
def test_ten_reports_at_once_make_one_job(api, play) -> None:
    with concurrent.futures.ThreadPoolExecutor(10) as pool:
        list(pool.map(lambda _: play.case("Busy Corner", "WATER_POOLING"), range(10)))
    n = api.db.execute("SELECT count(*) FILTER (WHERE duplicate_of IS NULL) AS jobs, count(*) AS reports FROM core.request").fetchone()
    assert n == {"jobs": 1, "reports": 10}


@pytest.mark.req("FR-06")
def test_moving_keeps_the_reference_and_replaces_the_work_order(api, play) -> None:
    ref, _ = play.case()
    r = play.order(f"{ref}-1", "wrong_division", 1, target_division="WATER", reason="Water, not waste")
    assert r.json()["reference"] == ref
    assert play.request(ref)["division"] == "WATER"
    orders = api.db.execute("SELECT correlation_id, status, division FROM core.work_order ORDER BY order_no").fetchall()
    assert [(o["correlation_id"], o["status"]) for o in orders] == [(f"{ref}-1", "REPLACED"), (f"{ref}-2", "OPEN")]
    assert play.order(f"{ref}-1", "completed", 2, outcome_code="WORK_DONE").json()["result"] == "IGNORED"
    assert play.request(ref)["status"] == "ASSIGNED"


@pytest.mark.req("FR-06", "FR-07")
def test_old_team_is_told_again_when_it_keeps_working(api, play) -> None:
    """Defect 1, found by reconciliation: the replaced order stayed open in ServiceNow."""
    ref, _ = play.case()
    play.order(f"{ref}-1", "wrong_division", 1, target_division="WATER", reason="Water, not waste")
    assert outbox(api, ref).count(("WORK", "cancel_order")) == 1
    assert play.order(f"{ref}-1", "started", 2).json()["result"] == "IGNORED"
    assert outbox(api, ref).count(("WORK", "cancel_order")) == 2


@pytest.mark.req("FR-09")
def test_third_move_waits_for_a_supervisor(api, play, operator) -> None:
    ref, _ = play.case()
    play.order(f"{ref}-1", "wrong_division", 1, target_division="WATER", reason="Not ours")
    play.order(f"{ref}-2", "wrong_division", 1, target_division="SOLID_WASTE", reason="Not ours")
    r = play.order(f"{ref}-3", "wrong_division", 1, target_division="WATER", reason="Not ours").json()
    assert "supervisor" in r["detail"] and play.request(ref)["needs_review"]
    assert [x["reference"] for x in operator.get("/console/v1/summary").json()["reviews"]] == [ref]
    done = operator.post(f"/console/v1/requests/{ref}/assign", json={"division": "WATER", "reason": "Site visit confirmed a leak"})
    assert done.status_code == 200
    after = play.request(ref)
    assert (after["division"], after["needs_review"]) == ("WATER", False)
    assert play.order(f"{ref}-4", "completed", 1, outcome_code="WORK_DONE").json()["result"] == "APPLIED"
    assert operator.post(f"/console/v1/requests/{ref}/assign", json={"division": "WATER", "reason": "Again"}).status_code == 409


@pytest.mark.req("FR-05", "FR-12")
def test_refused_message_is_kept_and_can_be_corrected(api, play, operator) -> None:
    ref, _ = play.case()
    bad = play.order(f"{ref}-1", "cancelled", 1, "needs-a-reason")
    assert (bad.status_code, bad.json()["code"], bad.json()["rule"]) == (422, "outcome_required", "BR-04")
    assert play.request(ref)["status"] == "RECEIVED"
    [kept] = operator.get("/console/v1/refused").json()
    assert (kept["message_id"], kept["reference"]) == ("needs-a-reason", ref)
    good = play.order(f"{ref}-1", "cancelled", 1, "needs-a-reason", outcome_code="NOT_FOUND")
    assert good.json()["result"] == "APPLIED" and operator.get("/console/v1/refused").json() == []


@pytest.mark.req("FR-10")
def test_withdrawing(api, play) -> None:
    ref, case_id = play.case("Shared Corner")
    linked, linked_case = play.case("Shared Corner")
    assert play.withdraw(case_id).json()["code"] == "others_depend"
    assert play.withdraw(linked_case).json()["result"] == "APPLIED"
    assert play.withdraw(case_id).json()["result"] == "APPLIED"
    assert play.request(ref)["outcome_code"] == "WITHDRAWN"
    assert ("WORK", "cancel_order") in outbox(api, ref)
    assert play.withdraw(case_id).json()["result"] == "IGNORED"


# --- rules PostgreSQL enforces even if the program is wrong ---

@pytest.mark.req("FR-03", "FR-04")
@pytest.mark.parametrize(("change", "error"), [
    ("status = 'CLOSED', closed_at = now()", "closed_needs_outcome"),
    ("status = 'LINKED'", "linked_needs_parent"), ("reference = 'CL-2026-999999'", "never change"),
    ("status = 'CLOSED', closed_at = now(), outcome_code = 'OTHER_REASON'", "needs a note")])
def test_database_refuses_bad_changes(api, play, change: str, error: str) -> None:
    ref, _ = play.case()
    with pytest.raises(psycopg.Error, match=error):
        api.db.execute(f"UPDATE core.request SET {change} WHERE reference = %s", (ref,))


@pytest.mark.req("FR-03")
def test_closed_requests_and_history_cannot_be_rewritten(api, play) -> None:
    ref, _ = play.case()
    play.order(f"{ref}-1", "completed", 1, outcome_code="WORK_DONE")
    with pytest.raises(psycopg.Error, match="closed and cannot change"):
        api.db.execute("UPDATE core.request SET status = 'ASSIGNED', outcome_code = NULL, closed_at = NULL")
    for statement in ("DELETE FROM core.event", "UPDATE core.event SET detail = 'x'"):
        with pytest.raises(psycopg.Error, match="append-only"):
            api.db.execute(statement)
