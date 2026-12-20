"""Turns the cities' raw files into counts, and loads those counts into the database.

    python -m civicloop.opendata.load toronto  clean.csv   > data/toronto_2025.csv
    python -m civicloop.opendata.load vancouver raw_311.csv > data/vancouver_sample.csv
"""

import csv
import hashlib
import json
import pathlib
import sys
from collections import Counter
from typing import Any, TextIO

import psycopg

HEADER = ["division", "request_type", "status", "closure_reason", "requests"]
COLUMNS = {  # our name: the column in each city's file
    "toronto": ("division", "request_type", "status", None),
    "vancouver": ("department", "service_request_type", "status", "closure_reason"),
}


def count(city: str, source: TextIO, out: TextIO) -> int:
    """Count requests by team, type, status and reason. No address or date is kept."""
    division, kind, status, reason = COLUMNS[city]
    totals = Counter((r[division].strip(), r[kind].strip(), r[status].strip(), (r[reason] or "").strip() if reason else "")
                     for r in csv.DictReader(source))
    w = csv.writer(out, lineterminator="\n")
    w.writerow(HEADER)
    for key, n in sorted(totals.items()):
        w.writerow([*key, n])
    return sum(totals.values())


def load_folder(conn: psycopg.Connection, folder: str) -> list[str]:
    """Load each file listed in sources.json, after checking its size and fingerprint."""
    base, report = pathlib.Path(folder), []
    for s in json.loads((base / "sources.json").read_text(encoding="utf-8")):
        data = (base / s["file"]).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        rows: list[dict[str, Any]] = list(csv.DictReader(data.decode("utf-8").splitlines()))
        total = sum(int(r["requests"]) for r in rows)
        if digest != s["sha256"] or total != s["rows"]:
            raise ValueError(f"{s['file']} does not match sources.json ({total:,} requests, {digest[:12]})")
        load: Any = conn.execute("""INSERT INTO opendata.load (city, file_name, sha256, row_count, rejected, provenance)
            VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (city, sha256) DO NOTHING RETURNING id""",
                                 (s["city"], s["original_file"], digest, total, s["rejected"], s["provenance"])).fetchone()
        if not load:
            report.append(f"{s['city']}: already loaded")
            continue
        with conn.cursor() as cur, cur.copy("""COPY opendata.outcome_count
                (load_id, division, request_type, status, closure_reason, requests) FROM STDIN""") as copy:
            for r in rows:
                copy.write_row((load[0] if isinstance(load, tuple) else load["id"], r["division"], r["request_type"],
                                r["status"], r["closure_reason"], int(r["requests"])))
        report.append(f"{s['city']}: {total:,} requests loaded")
    return report


if __name__ == "__main__":
    with open(sys.argv[2], encoding="utf-8", newline="") as f:
        print(f"{count(sys.argv[1], f, sys.stdout):,} requests", file=sys.stderr)
