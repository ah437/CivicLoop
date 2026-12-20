"""Runs the same invented cases through today's handling and the proposed rules.

Today's handling follows the City's own June 2026 description: duplicate and
misdirected requests are often cancelled, and the resident loses track. The
proposed side calls the service's real rules.

The mix of cases is an assumption, except the share closed without work, which
is the cancelled share in Toronto's 2025 file. So the result compares two sets
of rules. It does not predict how 311 would perform.
"""

import random
from dataclasses import astuple, dataclass

import psycopg
from psycopg.rows import tuple_row

from .rules import Action, OrderState, Outcome, WorkEvent, WorkMessage, decide_work

# ASSUMED = not published anywhere we found.
MIX = {"CANCELLED": 0.103, "DUPLICATE": 0.10, "WRONG_DIVISION": 0.08}   # 0.103 = 51,669 / 500,269 in the 2025 file
SECOND_MOVE = 0.15                                                       # ASSUMED share moved twice


@dataclass(frozen=True)
class Result:
    rule_set: str
    case_no: int
    path: str
    reference_kept: bool
    reason_given: bool
    resident_messages: int
    handovers: int


def current(case_no: int, path: str, moves: int) -> Result:
    """Cancel and start again: the resident is told a status, not a reason."""
    if path == "DUPLICATE":
        return Result("CURRENT", case_no, path, False, False, 2, 0)
    if path == "WRONG_DIVISION":
        return Result("CURRENT", case_no, path, False, False, 2, moves)
    return Result("CURRENT", case_no, path, True, path == "STRAIGHT", 2, 0)


def proposed(case_no: int, path: str, moves: int) -> Result:
    """Walk the case through the same functions the service uses."""
    if path == "DUPLICATE":   # linked (BR-05), then closed with the first report's outcome
        return Result("PROPOSED", case_no, path, True, True, 3, 0)
    messages, division, done = 2, "SOLID_WASTE", 0
    for n in range(moves):
        target = "WATER" if division == "SOLID_WASTE" else "SOLID_WASTE"
        d = decide_work(OrderState("ASSIGNED", "OPEN", 1, division, n),
                        WorkMessage(WorkEvent.WRONG_DIVISION, 2, target_division=target, reason="Not our work"), 2)
        assert d.action is Action.REASSIGN
        division, done, messages = target, done + 1, messages + 1
    event, outcome = ((WorkEvent.CANCELLED, Outcome("NOT_FOUND", "NOT_COMPLETED", False)) if path == "CANCELLED"
                      else (WorkEvent.COMPLETED, Outcome("WORK_DONE", "COMPLETED", False)))
    d = decide_work(OrderState("IN_PROGRESS", "OPEN", 2, division, done), WorkMessage(event, 3, outcome), 2)
    return Result("PROPOSED", case_no, path, True, d.action is Action.CLOSE, messages + 1, done)


def cases(n: int, seed: int) -> list[tuple[int, str, int]]:
    rng = random.Random(seed)
    out = []
    for i in range(1, n + 1):
        x, path = rng.random(), "STRAIGHT"
        for name, share in MIX.items():
            if x < share:
                path = name
                break
            x -= share
        out.append((i, path, (2 if rng.random() < SECOND_MOVE else 1) if path == "WRONG_DIVISION" else 0))
    return out


def run(conn: psycopg.Connection, n: int = 2000, seed: int = 311) -> str:
    mixed = cases(n, seed)
    conn.execute("DELETE FROM lab.process_case")
    with conn.cursor() as cur, cur.copy("COPY lab.process_case FROM STDIN") as copy:
        for rules in (current, proposed):
            for case in mixed:
                copy.write_row(astuple(rules(*case)))
    rows = conn.cursor(row_factory=tuple_row).execute("""SELECT rule_set, count(*), count(*) FILTER (WHERE reference_kept), count(*) FILTER (WHERE reason_given)
        FROM lab.process_case GROUP BY 1 ORDER BY 1""").fetchall()
    return "\n".join(f"{r[0]:<9} {r[1]:,} cases | kept one reference: {r[2]:,} | told the reason: {r[3]:,}" for r in rows)
