"""Labelled sample rows for the product page of the report, plus the real project log.

The usability answers are INVENTED and marked SAMPLE. Delete them before entering
a real session: DELETE FROM product.test_answer WHERE data_class = 'SAMPLE';
"""

import json
import pathlib
import random

import psycopg

SCENARIOS = ["completed", "duplicate", "wrong-division", "cancelled", "system-down"]
LOG = pathlib.Path("docs/product/project-log.json")


def load(conn: psycopg.Connection, log_path: pathlib.Path = LOG) -> str:
    rng = random.Random(311)
    answers = 0
    for round_no, version, weights in ((1, "A", (45, 30, 25)), (2, "B", (75, 18, 7))):
        for p in range(1, 7):
            for s in SCENARIOS:
                answer = rng.choices(["CORRECT", "UNSURE", "CONFIDENT_WRONG"], weights)[0]
                answers += conn.execute("""INSERT INTO product.test_answer
                    (round, participant, scenario, wording_version, answer, seconds, data_class)
                    VALUES (%s, %s, %s, %s, %s, %s, 'SAMPLE') ON CONFLICT DO NOTHING""",
                                        (round_no, f"S{round_no}{p:02d}", s, version, answer, rng.randint(6, 60))).rowcount
    log = json.loads(log_path.read_text(encoding="utf-8"))
    for r in log["releases"]:
        conn.execute("INSERT INTO product.release VALUES (%(version)s, %(date)s, %(summary)s) ON CONFLICT DO NOTHING", r)
    for d in log["decisions"]:
        conn.execute("""INSERT INTO product.decision VALUES (%(id)s, %(date)s, %(decision)s, %(title)s, %(evidence)s)
            ON CONFLICT DO NOTHING""", d)
    for i in log["incidents"]:
        conn.execute("""INSERT INTO ops.incident VALUES (%(id)s, %(title)s, %(kind)s, %(started_at)s, %(detected_at)s,
            %(resolved_at)s, %(root_cause)s, %(record)s) ON CONFLICT DO NOTHING""", i)
    return (f"{answers} SAMPLE usability answers (invented), {len(log['releases'])} releases, "
            f"{len(log['decisions'])} decisions, {len(log['incidents'])} incidents")
