"""The online wording test: what people see, and how their answers are scored.

Half the visitors see today's public record and half see CivicLoop's wording. Nobody sees both.
The right answers stay here, so the page never receives them.
"""

from typing import Any

import psycopg

from .wording import VERSION, resident_view

ROUND = 1
TODAY = "Today"
HAPPENED = {
    "DONE": "A crew fixed the problem",
    "NOT_FOUND": "A crew came, but couldn't find the problem",
    "JOINED": "Someone else had already reported it, so the two reports were combined",
    "MOVED": "It was passed to a different team",
    "REFUSED": "The City decided not to do the work",
    "CANNOT_TELL": "I can't tell from this",
}
NEXT = {
    "NOTHING": "Nothing for now",
    "REPORT_IF_BACK": "Report it again if the problem is still there",
    "REPORT_WITH_DETAIL": "Report it again with a better description of the place",
    "ASK": "Contact 311 to find out what happened",
    "CANNOT_TELL": "I don't know",
}
SURE = {"VERY": "Very sure", "SOMEWHAT": "Somewhat sure", "NOT": "Not sure"}

# scenario: (what the person reported, status in the public record, what is true, sensible next steps)
CASES: dict[str, tuple[str, str, str, set[str]]] = {
    "cancelled": ("Garbage bin not collected", "Cancelled", "NOT_FOUND", {"REPORT_WITH_DETAIL", "REPORT_IF_BACK"}),
    "duplicate": ("Water pooling on the road", "Cancelled", "JOINED", {"NOTHING"}),
    "wrong-division": ("Water pooling on the road", "In Progress", "MOVED", {"NOTHING"}),
    "completed": ("Garbage bin not collected", "Completed", "DONE", {"NOTHING", "REPORT_IF_BACK"}),
}
_STATE: dict[str, dict[str, Any]] = {
    "cancelled": {"status": "CLOSED", "outcome": "NOT_FOUND"},
    "duplicate": {"status": "LINKED", "linked_to": "CL-2026-001001"},
    "wrong-division": {"status": "ASSIGNED", "moves": 1},
    "completed": {"status": "CLOSED", "outcome": "WORK_DONE"},
}


def version_for(participant: str) -> str:
    """Take turns, so the two groups stay the same size."""
    return VERSION if int(participant[1:]) % 2 else TODAY


def cards(conn: psycopg.Connection, version: str) -> list[dict[str, Any]]:
    """The message for each case. CivicLoop's text comes from the product itself, so the test cannot drift from it."""
    out = []
    for scenario, (problem, status, _, _) in CASES.items():
        if version == TODAY:
            out.append({"scenario": scenario, "problem": problem, "headline": status, "what_happened": None, "next_step": None})
            continue
        s = _STATE[scenario]
        outcome: Any = conn.execute("SELECT family, resident_text, next_step FROM ref.outcome WHERE code = %s",
                                    (s.get("outcome"),)).fetchone() or {}
        view = resident_view({"reference": "", "problem": problem, "team": "the water team", "family": None, "resident_text": None,
                              "next_step": None, "linked_to": None, "needs_review": False, "moves": 0, "outcome_note": None}
                             | s | dict(outcome), [])
        out.append({"scenario": scenario} | {k: view[k] for k in ("problem", "headline", "what_happened", "next_step")})
    return out


def score(scenario: str, happened: str, next_step: str, sure: str) -> str:
    """CORRECT when both parts are right. Being wrong and sure is worse than not knowing."""
    _, _, truth, sensible = CASES[scenario]
    if happened == truth and next_step in sensible:
        return "CORRECT"
    if sure == "NOT" or "CANNOT_TELL" in (happened, next_step) or next_step == "ASK":
        return "UNSURE"
    return "CONFIDENT_WRONG"


def results(conn: psycopg.Connection) -> str:
    """Counts by case and version, from people who had not seen the project before."""
    rows: Any = conn.execute("""SELECT a.scenario, a.wording_version AS version, count(*) AS n,
            count(*) FILTER (WHERE a.answer = 'CORRECT') AS correct, count(*) FILTER (WHERE a.answer = 'UNSURE') AS unsure,
            count(*) FILTER (WHERE a.answer = 'CONFIDENT_WRONG') AS wrong
        FROM product.test_answer a LEFT JOIN product.test_participant p USING (participant)
        WHERE a.data_class = 'REAL' AND NOT coalesce(p.seen_before, false) GROUP BY 1, 2 ORDER BY 1, 2""").fetchall()
    if not rows:
        return "No real answers yet"
    lines = [f"{'case':<16}{'wording':<9}{'people':>7}{'correct':>9}{'unsure':>8}{'sure but wrong':>16}"]
    lines += ["{:<16}{:<9}{:>7}{:>9}{:>8}{:>16}".format(*(r.values() if isinstance(r, dict) else r)) for r in rows]
    comments: Any = conn.execute("SELECT participant, comment FROM product.test_participant WHERE comment <> '' ORDER BY 1").fetchall()
    return "\n".join([*lines, *(" ".join(("\n" + c[0] + ":", c[1])) for c in (tuple(r.values()) if isinstance(r, dict) else r for r in comments))])
