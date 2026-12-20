"""The business rules, as plain functions with no database or network.

Each function answers one question from the decision tables in
docs/business/decision-tables.md. The rule numbers match that document.
"""

from dataclasses import dataclass, field
from enum import StrEnum

from .errors import refused


class WorkEvent(StrEnum):
    ACCEPTED = "order.accepted"
    STARTED = "order.started"
    COMPLETED = "order.completed"
    CANCELLED = "order.cancelled"
    WRONG_DIVISION = "order.wrong_division"


class Action(StrEnum):
    IGNORE = "IGNORE"
    MOVE = "MOVE"            # change the status
    CLOSE = "CLOSE"          # close with an outcome
    REASSIGN = "REASSIGN"    # replace the work order
    REVIEW = "REVIEW"        # a supervisor must decide


@dataclass(frozen=True)
class Outcome:
    code: str
    family: str
    needs_note: bool


@dataclass(frozen=True)
class OrderState:
    """What we know when a work message arrives."""

    request_status: str
    order_status: str
    last_sequence: int
    division: str
    moves: int


@dataclass(frozen=True)
class WorkMessage:
    event: WorkEvent
    sequence: int
    outcome: Outcome | None = None
    note: str | None = None
    target_division: str | None = None
    reason: str | None = None


@dataclass(frozen=True)
class Decision:
    action: Action
    to_status: str | None = None
    detail: str = ""
    extra: dict = field(default_factory=dict)


def decide_work(state: OrderState, msg: WorkMessage, max_moves: int) -> Decision:
    """Decide what one work-order message does to a request."""
    # BR-08: late messages are kept in the history but change nothing.
    if state.order_status == "REPLACED":
        return Decision(Action.IGNORE, detail="This work order was replaced when the request moved to another team")
    if state.request_status == "CLOSED" or state.order_status == "DONE":
        return Decision(Action.IGNORE, detail="The request was already closed")
    if msg.sequence <= state.last_sequence:
        return Decision(Action.IGNORE, detail=f"Older than message {state.last_sequence}, which was already applied")

    match msg.event:
        case WorkEvent.ACCEPTED:
            if state.request_status == "IN_PROGRESS":
                return Decision(Action.IGNORE, detail="Work has already started")
            return Decision(Action.MOVE, "ASSIGNED", "The team accepted the work order")
        case WorkEvent.STARTED:
            return Decision(Action.MOVE, "IN_PROGRESS", "The team started work")
        case WorkEvent.COMPLETED:
            _check_outcome(msg, "COMPLETED", "BR-02", "A completed work order needs an outcome")
            assert msg.outcome
            return Decision(Action.CLOSE, "CLOSED", "The team finished the work")
        case WorkEvent.CANCELLED:
            _check_outcome(msg, "NOT_COMPLETED", "BR-04", "A cancelled work order needs a reason from the approved list")
            assert msg.outcome
            return Decision(Action.CLOSE, "CLOSED", "The team closed the request without doing the work")
        case WorkEvent.WRONG_DIVISION:
            return _decide_move(state, msg, max_moves)


def _check_outcome(msg: WorkMessage, family: str, rule: str, missing: str) -> None:
    if msg.outcome is None:
        raise refused("outcome_required", missing, rule=rule, field="outcome_code")
    if msg.outcome.family != family:
        raise refused("outcome_not_allowed", f"Outcome {msg.outcome.code} cannot be used here",
                      rule=rule, field="outcome_code")
    if msg.outcome.needs_note and not (msg.note or "").strip():
        raise refused("note_required", f"Outcome {msg.outcome.code} needs a note for the resident",
                      rule=rule, field="note")


def _decide_move(state: OrderState, msg: WorkMessage, max_moves: int) -> Decision:
    if not msg.target_division:
        raise refused("target_required", "Say which team should take the request", rule="BR-06", field="target_division")
    if msg.target_division == state.division:
        raise refused("same_division", "The request is already with that team", rule="BR-06", field="target_division")
    if not (msg.reason or "").strip():
        raise refused("reason_required", "Say why the request belongs to another team", rule="BR-06", field="reason")
    if state.moves >= max_moves:
        return Decision(Action.REVIEW, detail=f"Moved {state.moves} times already, so a supervisor must decide")
    return Decision(Action.REASSIGN, "ASSIGNED", f"Moved to another team: {msg.reason}",
                    {"target_division": msg.target_division})


def decide_withdrawal(status: str, linked_reports: int) -> Decision:
    """BR-09: a resident can withdraw an open request that nobody else depends on."""
    if status == "CLOSED":
        return Decision(Action.IGNORE, detail="The request was already closed")
    if linked_reports:
        raise refused("others_depend", f"{linked_reports} other report(s) are linked to this request",
                      rule="BR-09", field="event")
    return Decision(Action.CLOSE, "CLOSED", "The resident withdrew the request")


def retry_delay(attempt: int, base: float, cap: float, jitter: float) -> float:
    """Wait longer after each failure. `jitter` is 0 to 1 and spreads retries out."""
    return min(cap, base * 2 ** (attempt - 1)) * (0.75 + 0.5 * jitter)
