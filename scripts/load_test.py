"""Sends simulated reports at a steady rate and checks that updates arrive on time.

    python scripts/load_test.py --per-minute 20 --minutes 10

Needs the simulators' address (SIMULATOR_URL) and a connection that can read the
reporting views (REPORT_DATABASE_URL). Exits with 1 if a target is missed.
"""

import argparse
import os
import random
import sys
import time
import uuid

import httpx
import psycopg

MIX = {"completed": 60, "cancelled": 13, "duplicate": 12, "wrong-division": 10, "system-down": 5}

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--per-minute", type=float, default=20)
p.add_argument("--minutes", type=float, default=10)
p.add_argument("--faults", action="store_true", help="also break the outside systems now and then")
a = p.parse_args()
sim, rng = os.environ.get("SIMULATOR_URL", "http://localhost:8100"), random.Random(311)
total, gap = round(a.per_minute * a.minutes), 60 / a.per_minute
db = psycopg.connect(os.environ["REPORT_DATABASE_URL"], autocommit=True)
before = db.execute("SELECT coalesce(max(message_id), 0) FROM report.fact_message").fetchone()[0]
start = time.monotonic()
with httpx.Client(base_url=sim, timeout=20) as http:
    for n in range(total):
        time.sleep(max(0, start + n * gap - time.monotonic()))
        scenario = rng.choices(list(MIX), list(MIX.values()))[0]
        http.post("/control/scenarios", json={"scenario": scenario, "run_id": str(uuid.uuid4())}).raise_for_status()
        if a.faults and rng.random() < 0.10:
            http.post("/control/faults", json=rng.choice([
                {"system": "WORK", "kind": "down", "seconds": 4}, {"system": "CRM", "kind": "busy", "calls": 2},
                {"system": "CRM", "kind": "lose_reply", "calls": 1}, {"system": "WORK", "kind": "lose_reply", "calls": 1},
                {"system": "WORK", "kind": "slow", "calls": 1}, {"system": "CRM", "kind": "rename_field", "calls": 1}]))
sent_in = time.monotonic() - start
QUERY = """SELECT count(*), count(*) FILTER (WHERE state = 'PENDING'), count(*) FILTER (WHERE state = 'PARKED'),
    coalesce(sum(within_target), 0), percentile_cont(0.5) WITHIN GROUP (ORDER BY seconds_to_send),
    percentile_cont(0.95) WITHIN GROUP (ORDER BY seconds_to_send), max(seconds_to_send)
    FROM report.fact_message WHERE message_id > %s"""
for _ in range(120):     # wait until everything that can be sent has been sent
    time.sleep(2)
    row = db.execute(QUERY, (before,)).fetchone()
    if row[1] == 0 and row[0] > 0:
        time.sleep(6)
        if db.execute(QUERY, (before,)).fetchone()[:2] == row[:2]:
            break
row = db.execute(QUERY, (before,)).fetchone()
messages, waiting, parked, on_time, p50, p95, slowest = row
print(f"{total:,} reports in {sent_in:.0f} s ({total / max(sent_in, gap) * 60:.0f} a minute), {messages:,} messages out")
print(f"on time (60 s): {on_time:,} of {messages:,} ({on_time / messages:.1%})  stopped: {parked}  still waiting: {waiting}")
print(f"seconds to send: half within {p50:.2f}, 95% within {p95:.2f}, slowest {slowest:.2f}")
sys.exit(0 if on_time / messages >= 0.95 and waiting == 0 else 1)
