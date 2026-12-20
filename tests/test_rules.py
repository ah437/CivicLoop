"""The decision tables, row by row. No database."""

import pytest

from civicloop.errors import Problem
from civicloop.rules import Action, OrderState, Outcome, WorkEvent, WorkMessage, decide_withdrawal, decide_work, retry_delay

DONE, NOT_FOUND = Outcome("WORK_DONE", "COMPLETED", False), Outcome("NOT_FOUND", "NOT_COMPLETED", False)
OTHER = Outcome("OTHER_REASON", "NOT_COMPLETED", True)


def state(request: str = "ASSIGNED", order: str = "OPEN", last: int = 1, moves: int = 0) -> OrderState:
    return OrderState(request, order, last, "SOLID_WASTE", moves)


def decide(event: str, s: OrderState | None = None, sequence: int = 2, **kw):  # type: ignore[no-untyped-def]
    return decide_work(s or state(), WorkMessage(WorkEvent(event), sequence, **kw), max_moves=2)


@pytest.mark.req("FR-03")
@pytest.mark.parametrize(("event", "start", "end"), [
    ("order.accepted", "RECEIVED", "ASSIGNED"), ("order.accepted", "ASSIGNED", "ASSIGNED"),
    ("order.started", "RECEIVED", "IN_PROGRESS"), ("order.started", "ASSIGNED", "IN_PROGRESS")])
def test_progress_moves_the_status(event: str, start: str, end: str) -> None:
    d = decide(event, state(start))
    assert (d.action, d.to_status) == (Action.MOVE, end)


@pytest.mark.req("FR-07")
@pytest.mark.parametrize("s", [state(order="REPLACED"), state("CLOSED", "DONE"), state(last=2), state(last=9)])
def test_late_or_old_messages_change_nothing(s: OrderState) -> None:
    assert decide("order.started", s).action is Action.IGNORE


@pytest.mark.req("FR-07")
def test_accepting_after_work_started_does_not_go_back() -> None:
    assert decide("order.accepted", state("IN_PROGRESS")).action is Action.IGNORE


@pytest.mark.req("FR-04", "FR-05")
@pytest.mark.parametrize(("event", "kw"), [
    ("order.completed", {"outcome": DONE}), ("order.cancelled", {"outcome": NOT_FOUND}),
    ("order.cancelled", {"outcome": OTHER, "note": "The road is closed until May"})])
def test_closing_with_a_valid_outcome(event: str, kw: dict) -> None:
    assert decide(event, **kw).action is Action.CLOSE


@pytest.mark.req("FR-04", "FR-05")
@pytest.mark.parametrize(("event", "kw", "code", "rule"), [
    ("order.completed", {}, "outcome_required", "BR-02"), ("order.cancelled", {}, "outcome_required", "BR-04"),
    ("order.completed", {"outcome": NOT_FOUND}, "outcome_not_allowed", "BR-02"),
    ("order.cancelled", {"outcome": DONE}, "outcome_not_allowed", "BR-04"),
    ("order.cancelled", {"outcome": OTHER}, "note_required", "BR-04"),
    ("order.cancelled", {"outcome": OTHER, "note": "  "}, "note_required", "BR-04")])
def test_closing_without_a_good_reason_is_refused(event: str, kw: dict, code: str, rule: str) -> None:
    with pytest.raises(Problem) as e:
        decide(event, **kw)
    assert (e.value.code, e.value.extra["rule"], e.value.status) == (code, rule, 422)


@pytest.mark.req("FR-06")
def test_wrong_team_moves_the_request() -> None:
    d = decide("order.wrong_division", target_division="WATER", reason="A leak")
    assert (d.action, d.extra) == (Action.REASSIGN, {"target_division": "WATER"})


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(("kw", "code"), [
    ({"reason": "x"}, "target_required"), ({"target_division": "SOLID_WASTE", "reason": "x"}, "same_division"),
    ({"target_division": "WATER"}, "reason_required"), ({"target_division": "WATER", "reason": " "}, "reason_required")])
def test_moving_needs_a_new_team_and_a_reason(kw: dict, code: str) -> None:
    with pytest.raises(Problem) as e:
        decide("order.wrong_division", **kw)
    assert e.value.code == code


@pytest.mark.req("FR-09")
@pytest.mark.parametrize(("moves", "action"), [(0, Action.REASSIGN), (1, Action.REASSIGN), (2, Action.REVIEW), (3, Action.REVIEW)])
def test_third_move_goes_to_a_supervisor(moves: int, action: Action) -> None:
    assert decide("order.wrong_division", state(moves=moves), target_division="WATER", reason="x").action is action


@pytest.mark.req("FR-10")
def test_withdrawal() -> None:
    assert decide_withdrawal("ASSIGNED", 0).action is Action.CLOSE
    assert decide_withdrawal("CLOSED", 0).action is Action.IGNORE
    with pytest.raises(Problem):
        decide_withdrawal("ASSIGNED", 1)


@pytest.mark.req("NFR-02")
def test_waits_grow_and_stay_under_the_cap() -> None:
    waits = [retry_delay(n, 2, 60, 0.5) for n in range(1, 9)]
    assert waits == [2, 4, 8, 16, 32, 60, 60, 60]
    assert retry_delay(1, 2, 60, 0) == 1.5 and retry_delay(1, 2, 60, 1) == 2.5
