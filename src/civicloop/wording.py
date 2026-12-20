"""What a resident reads. This is the product: say what happened, why, and what to do next.

This is wording version B. docs/product/wording-test.md compares it with a plain system wording (A).
"""

from typing import Any

VERSION = "B"
CONTACT = "Questions? Contact 311 and give your reference number."


def resident_view(r: dict[str, Any], updates: list[dict[str, Any]]) -> dict[str, Any]:
    """`r` is one request joined to its team, outcome and linked request."""
    closed = r["status"] == "CLOSED"
    team = r["team"]
    if closed:
        headline = {"COMPLETED": "Done", "NOT_COMPLETED": "Closed. The work was not done",
                    "WITHDRAWN": "Closed at your request"}[r["family"]]
        what, following = r["resident_text"], r["next_step"]
        if r["linked_to"]:
            what = f"Someone reported this problem before you, so we joined your report to theirs ({r['linked_to']}). {what}"
    elif r["status"] == "LINKED":
        headline = "Already reported. We joined the two reports"
        what = (f"Someone reported this problem before you. Your report is joined to {r['linked_to']}, "
                f"and {team} is working on both as one job.")
        following = "You do not need to do anything. You will get the same answer as the first report."
    elif r["needs_review"]:
        headline = "We are deciding which team should do this"
        what = "More than one team has looked at your request. A supervisor is choosing the right one."
        following = "You do not need to do anything. Your reference number stays the same."
    elif r["status"] == "IN_PROGRESS":
        headline, what = "Work has started", f"{_cap(team)} is working on it."
        following = "You do not need to do anything. We will tell you the result."
    elif r["status"] == "ASSIGNED":
        headline, what = "With the right team", f"{_cap(team)} has your request."
        if r["moves"]:
            headline = "Moved to the right team"
            what = f"Your request first went to a different team. {_cap(team)} has it now."
        following = "You do not need to do anything. Your reference number stays the same."
    else:
        headline, what = "We have your report", f"We are sending it to {team}."
        following = "You do not need to do anything."
    return {"reference": r["reference"], "problem": r["problem"], "headline": headline, "what_happened": what,
            "note": r["outcome_note"] if closed else None, "next_step": following, "contact": CONTACT,
            "is_final": closed, "updates": updates, "wording_version": VERSION}


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


# One short line per applied step, for the resident's list of updates.
def update_line(kind: str, *, to_division: str, team: str) -> str | None:
    return {
        "case.created": "You reported the problem",
        "request.linked": "We joined your report to an earlier one",
        "order.confirmed": f"We sent it to {team}",
        "order.accepted": f"{_cap(team)} accepted it",
        "order.started": "Work started",
        "order.wrong_division": f"We moved it to {team}",
        "supervisor.assigned": f"A supervisor sent it to {team}",
        "order.completed": "The team closed it: done",
        "order.cancelled": "The team closed it: not done",
        "linked.closed": "The joined report was closed, so yours was too",
        "case.withdrawn": "You cancelled the request",
    }.get(kind)
