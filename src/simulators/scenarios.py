"""The five demonstration stories. They play residents and crews; CivicLoop does the rest."""

from dataclasses import dataclass, field

BIN, WATER = "BIN_NOT_COLLECTED", "WATER_POOLING"


@dataclass(frozen=True)
class Step:
    event: str
    outcome_code: str | None = None
    note: str | None = None
    target_division: str | None = None
    reason: str | None = None
    repeats: int = 0          # send the same message again this many times
    wait: float = 1           # in steps, after the step before


@dataclass(frozen=True)
class Story:
    request_type: str
    place: str
    orders: list[list[Step]]          # what the crew does with the 1st order, the 2nd order, ...
    reports: int = 1
    division: str | None = None       # set when the agent picked the wrong team
    failed_creates: int = 0           # how often ServiceNow is down when we create the order
    late: dict[int, Step] = field(default_factory=dict)  # sent by the 1st crew after the 2nd order exists


_ACCEPT, _START = Step("order.accepted"), Step("order.started")

STORIES: dict[str, Story] = {
    "completed": Story(BIN, "12 Sample Street", [[_ACCEPT, _START, Step("order.completed", "WORK_DONE", repeats=1)]]),
    "duplicate": Story(WATER, "Sample Street at Test Avenue", [[
        _ACCEPT, Step("order.started", wait=2.5), Step("order.completed", "WORK_DONE", wait=2)]], reports=2),
    "wrong-division": Story(WATER, "40 Example Road", [
        [_ACCEPT, Step("order.wrong_division", target_division="WATER", reason="Water on the road, not a missed collection")],
        [_ACCEPT, _START, Step("order.completed", "WORK_DONE")]],
        division="SOLID_WASTE", late={1: Step("order.started", wait=1.5)}),
    "cancelled": Story(BIN, "7 Placeholder Crescent", [[_ACCEPT, _START, Step("order.cancelled", "NOT_FOUND",
        note="The crew checked both sides of the street and the lane behind it.")]]),
    "system-down": Story(BIN, "95 Demo Boulevard", [[_ACCEPT, _START, Step("order.completed", "WORK_DONE")]], failed_creates=3),
}
