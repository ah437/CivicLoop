"""What residents read. Plain rules that keep every message useful."""

import itertools

import pytest

from civicloop.wording import resident_view, update_line

BASE = {"reference": "CL-2026-001001", "problem": "Water pooling on the road", "status": "RECEIVED", "team": "the water team",
        "family": None, "resident_text": None, "next_step": None, "linked_to": None, "needs_review": False, "moves": 0, "outcome_note": None}
DONE = {"status": "CLOSED", "family": "COMPLETED", "resident_text": "A crew visited and finished the work.", "next_step": "Report it again if needed."}
STATES = {
    "new": {}, "assigned": {"status": "ASSIGNED"}, "moved": {"status": "ASSIGNED", "moves": 1}, "started": {"status": "IN_PROGRESS"},
    "linked": {"status": "LINKED", "linked_to": "CL-2026-000999"}, "review": {"status": "ASSIGNED", "needs_review": True, "moves": 2},
    "done": DONE, "linked and done": DONE | {"linked_to": "CL-2026-000999"},
    "not done": DONE | {"family": "NOT_COMPLETED", "resident_text": "The crew could not find it.", "outcome_note": "Checked twice"},
    "withdrawn": DONE | {"family": "WITHDRAWN"}}


@pytest.mark.req("FR-11")
@pytest.mark.parametrize("name", STATES)
def test_every_state_says_what_happened_and_what_to_do(name: str) -> None:
    v = resident_view(BASE | STATES[name], [])
    for part in ("headline", "what_happened", "next_step", "contact"):
        assert len(v[part]) > 3, part
    words = " ".join(str(v[p]) for p in ("headline", "what_happened", "next_step")).lower()
    for jargon in ("cancelled", "work order", "division", "status", "reassigned", "duplicate", "none"):
        assert jargon not in words


@pytest.mark.req("FR-11")
def test_different_states_have_different_headlines() -> None:
    headlines = {n: resident_view(BASE | s, [])["headline"] for n, s in STATES.items() if n != "linked and done"}
    for a, b in itertools.combinations(headlines, 2):
        assert headlines[a] != headlines[b], (a, b)


@pytest.mark.req("FR-11")
def test_team_note_appears_only_when_the_request_is_closed() -> None:
    assert resident_view(BASE | STATES["not done"], [])["note"] == "Checked twice"
    assert resident_view(BASE | {"status": "IN_PROGRESS", "outcome_note": "internal"}, [])["note"] is None


@pytest.mark.req("FR-11")
def test_unknown_steps_are_left_out_of_the_updates() -> None:
    assert update_line("something.internal", to_division="WATER", team="the water team") is None
