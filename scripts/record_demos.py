"""Saves real runs of the demonstration, so the website also works without the service.

    python scripts/record_demos.py http://localhost:8000
"""

import json
import pathlib
import sys
import time
from datetime import date

import httpx

base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
out = pathlib.Path(__file__).parents[1] / "web" / "assets" / "recordings"
out.mkdir(parents=True, exist_ok=True)
with httpx.Client(base_url=base, timeout=10) as http:
    for scenario in ("completed", "duplicate", "wrong-division", "cancelled", "system-down"):
        run_id = http.post("/public/v1/demo-runs", json={"scenario": scenario}).raise_for_status().json()["run_id"]
        start, frames, quiet = time.monotonic(), [], 0
        while quiet < 8 and time.monotonic() - start < 90:
            time.sleep(0.4)
            run = http.get(f"/public/v1/demo-runs/{run_id}").raise_for_status().json()
            if run["requests"] and (not frames or frames[-1]["run"] != run):
                frames.append({"at": round((time.monotonic() - start) * 1000), "run": run})
            quiet = quiet + 1 if run["finished"] else 0
        if not frames[-1]["run"]["finished"]:
            sys.exit(f"{scenario} did not finish")
        (out / f"{scenario}.json").write_text(json.dumps(
            {"scenario": scenario, "recorded_on": date.today().isoformat(), "frames": frames}, separators=(",", ":")), encoding="utf-8")
        print(f"{scenario}: {len(frames)} frames, {frames[-1]['at'] / 1000:.1f} s")
    for city in ("toronto", "vancouver"):
        data = http.get(f"/public/v1/open-data/{city}", params={"top": 50}).raise_for_status().json()
        (out / f"{city}.json").write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
