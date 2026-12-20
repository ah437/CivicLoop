"""Runs everything without Docker. Needs PostgreSQL 16 or newer.

    ADMIN_DATABASE_URL=postgresql://postgres:...@localhost:5432/civicloop python scripts/run_local.py

Creates the tables and logins, then starts the API, the worker and the simulators.
Stop with Ctrl+C.
"""

import os
import pathlib
import signal
import subprocess
import sys
import time

from psycopg.conninfo import conninfo_to_dict

root = pathlib.Path(__file__).parents[1]
env = dict(os.environ)
for line in (root / ".env").read_text(encoding="utf-8").splitlines():
    name, _, value = line.partition("=")
    if value and not line.startswith("#"):
        env.setdefault(name, value)
admin = env.get("ADMIN_DATABASE_URL") or sys.exit("Set ADMIN_DATABASE_URL first")
where = conninfo_to_dict(admin)
env["DATABASE_URL"] = (f"postgresql://civicloop_app:{env['APP_DB_PASSWORD']}@{where.get('host', 'localhost')}:"
                       f"{where.get('port', 5432)}/{where.get('dbname', 'civicloop')}")
port, sim = env.get("API_PORT", "8000"), env.get("SIMULATOR_PORT", "8100")
env |= {"CRM_CLIENT_SECRET": env["SIM_CRM_CLIENT_SECRET"], "WORK_CLIENT_SECRET": env["SIM_WORK_CLIENT_SECRET"], "CRM_BASE_URL": f"http://localhost:{sim}/salesforce", "WORK_BASE_URL": f"http://localhost:{sim}/servicenow",
        "SIMULATOR_URL": f"http://localhost:{sim}", "CIVICLOOP_URL": f"http://localhost:{port}", "WEB_DIR": str(root / "web")}
py = sys.executable
for step in (["setup"], ["load-open-data"], ["process-test"], ["sample-data"]):
    subprocess.run([py, "-m", "civicloop.cli", *step], env=env | {"ADMIN_DATABASE_URL": admin}, cwd=root, check=True)
programs = [
    [py, "-m", "uvicorn", "--factory", "simulators.app:create_app", "--port", sim, "--no-access-log"],
    [py, "-m", "uvicorn", "--factory", "civicloop.api.app:create_app", "--port", port, "--no-access-log"],
    [py, "-m", "civicloop.cli", "worker"],
]
running = [subprocess.Popen(p, env=env, cwd=root) for p in programs]
print(f"\nOpen http://localhost:{port}\n", flush=True)
signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
try:
    while all(p.poll() is None for p in running):
        time.sleep(1)
except KeyboardInterrupt:
    pass
finally:
    for p in running:
        p.terminate()
    for p in running:
        p.wait(15)
