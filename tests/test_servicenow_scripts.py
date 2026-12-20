"""Runs the two ServiceNow scripts themselves, on stand-ins for ServiceNow's objects.

This proves the scripts' logic and that the API accepts what they send. It does not prove
that a real instance runs them the same way; see docs/status.md.
"""

import json
import pathlib
import shutil
import subprocess

import pytest

pytestmark = [pytest.mark.req("FR-03"), pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")]
ACCEPT, START = {"u_accepted": "1"}, {"state": "2"}
DONE = {"state": "3", "u_outcome_code": "WORK_DONE"}
NOT_FOUND = {"state": "3", "u_outcome_code": "NOT_FOUND", "u_note": "Checked both sides"}
MOVE = {"u_target_division": "WATER", "u_move_reason": "Water on the road"}


def play(*changes: dict, http: list[list[int]] | None = None, user: str = "crew.member") -> dict:
    out = subprocess.run(["node", str(pathlib.Path(__file__).with_name("glide.js"))], text=True, capture_output=True, check=True,  # noqa: S607
                         input=json.dumps({"user": user, "changes": changes, "http": http or []}))
    return json.loads(out.stdout)


def test_each_crew_change_queues_the_right_event() -> None:
    seen = [e["u_body"]["event"] for e in play(ACCEPT, {"u_note": "On the way"}, START, DONE)["events"]]
    assert seen == ["order.accepted", "order.started", "order.completed"]
    assert play(NOT_FOUND)["events"][0]["u_body"]["event"] == "order.cancelled"
    assert play(MOVE)["events"][0]["u_body"] | {"target_division": "WATER"} == play(MOVE)["events"][0]["u_body"]


def test_our_own_updates_do_not_come_back_as_events() -> None:
    assert play({"state": "4"}, MOVE, user="civicloop.integration")["events"] == []


def test_sender_keeps_order_and_tries_again_after_an_outage() -> None:
    out = play(ACCEPT, START, DONE, http=[[200, 503], [0], [200, 200]])
    assert [b["event"] for b in out["sent"]] == ["order.accepted", "order.started", "order.started", "order.completed"]
    assert [(e["u_state"], e["u_tries"]) for e in out["events"]] == [("sent", "1"), ("sent", "3"), ("sent", "1")]


def test_refused_event_stops_and_does_not_hold_the_next_one() -> None:
    out = play(ACCEPT, START, http=[[422, 200]])
    assert [e["u_state"] for e in out["events"]] == ["stopped", "sent"]


def test_the_api_accepts_what_the_scripts_send(api) -> None:
    case = {"event": "case.created", "message_id": "500-created", "occurred_at": "2026-12-20T15:00:00Z", "case_id": "500SM0000000001",
            "request_type": "BIN_NOT_COLLECTED", "location_key": "1 Script Road"}
    reference = api.http.post("/v1/events/cases", json=case, headers=api.crm).raise_for_status().json()["reference"]
    for event in play(ACCEPT, START, NOT_FOUND)["events"]:
        body = event["u_body"] | {"correlation_id": f"{reference}-1"}
        assert api.http.post("/v1/events/work-orders", json=body, headers=api.work).json()["result"] == "APPLIED"
    row = api.db.execute("SELECT status, outcome_code, outcome_note FROM core.request").fetchone()
    assert row == {"status": "CLOSED", "outcome_code": "NOT_FOUND", "outcome_note": "Checked both sides"}
