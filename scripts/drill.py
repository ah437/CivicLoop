"""Breaks one thing on purpose, then measures how long it takes to notice and to recover.

    python scripts/drill.py sign-in        Salesforce refuses our token
    python scripts/drill.py asleep         ServiceNow stops answering for 45 seconds
    python scripts/drill.py renamed        ServiceNow renames a field we depend on

Run it against your own copy only. Where cookies are HTTPS-only, as in Azure, set CIVICLOOP_URL to the https address. Reads the console password from .env. Follow along in
docs/operations/README.md, and write down what you saw before you read the result.
"""

import os
import pathlib
import sys
import time
from datetime import UTC, datetime

import httpx

DRILLS = {
    "sign-in": ({"system": "CRM", "kind": "reject_token", "seconds": 20}, True),
    "asleep": ({"system": "WORK", "kind": "down", "seconds": 45}, False),
    "renamed": ({"system": "WORK", "kind": "rename_field", "seconds": 20}, True),
}
name = sys.argv[1] if len(sys.argv) > 1 else ""
if name not in DRILLS:
    sys.exit(__doc__)
fault, needs_replay = DRILLS[name]
env = dict(line.split("=", 1) for line in (pathlib.Path(__file__).parents[1] / ".env").read_text(encoding="utf-8").splitlines()
           if "=" in line and not line.startswith("#"))
# Stop at the first refusal: a drill that carries on after one would measure nothing.
api = httpx.Client(base_url=os.environ.get("CIVICLOOP_URL", "http://localhost:8000"), headers={"X-CivicLoop-Request": "1"}, timeout=15,
                   event_hooks={"response": [lambda r: r.raise_for_status()]})
sim = httpx.Client(base_url=os.environ.get("SIMULATOR_URL", "http://localhost:8100"), timeout=15)
api.post("/console/v1/session", json={"username": env.get("CONSOLE_USER", "operator"), "password": env["CONSOLE_PASSWORD"]}).raise_for_status()


def wait(check, seconds=180):  # type: ignore[no-untyped-def]
    while not (value := check()):
        if time.monotonic() - start > seconds:
            sys.exit("the drill did not finish in time; look at the operations page")
        time.sleep(0.5)
    return value


place = f"{name} drill {datetime.now(UTC):%H%M%S}"
start, began = time.monotonic(), datetime.now(UTC)
sim.post("/control/faults", json=fault).raise_for_status()
sim.post("/control/cases", json={"request_type": "BIN_NOT_COLLECTED", "location": place, "scenario": "completed"}).raise_for_status()
request = wait(lambda: next((r for r in api.get("/console/v1/recent").json() if datetime.fromisoformat(r["created_at"]) >= began), None))
url = f"/console/v1/requests/{request['reference']}"
trouble = wait(lambda: next((m for m in api.get(url).json()["system"]["messages"] if m["result"] in ("RETRY", "PARKED")), None))
noticed = time.monotonic() - start
print(f"{request['reference']}: noticed after {noticed:.0f} s: {trouble['detail']}")
if needs_replay:
    time.sleep(max(0, fault["seconds"] + 1 - (time.monotonic() - start)))     # someone repairs the cause
    for _ in range(5):
        for m in api.get("/console/v1/parked").json():
            if m["reference"] == request["reference"]:
                api.post(f"/console/v1/parked/{m['id']}/replay").raise_for_status()
                print(f"message {m['id']} sent again")
        time.sleep(2)
wait(lambda: api.get(url).json()["status"] == "CLOSED")
print(f"{request['reference']}: closed normally {time.monotonic() - start:.0f} s after the fault began")
print(f"started {began:%Y-%m-%dT%H:%M:%SZ}, recovered {datetime.now(UTC):%Y-%m-%dT%H:%M:%SZ}")
