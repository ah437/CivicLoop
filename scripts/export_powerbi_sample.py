"""Saves the reporting views as CSV files, so the Power BI report opens with no database.

    REPORT_DATABASE_URL=... python scripts/export_powerbi_sample.py

Every request in these files is simulated. The runs took place on one day, so the
export spreads requests over the 14 days before it, to give the trend charts
something to draw. Durations, failures and counts are exactly as measured.
"""

import csv
import datetime as dt
import decimal
import os
import pathlib
import zlib

import psycopg

SPREAD_DAYS, STEP_REQUESTS = 14, 150
out = pathlib.Path(__file__).parents[1] / "powerbi" / "sample"


def shift(key: str) -> dt.timedelta:
    """The same request always moves by the same number of days."""
    return dt.timedelta(days=zlib.crc32(key.encode()) % SPREAD_DAYS)


def text(v: object) -> object:
    if isinstance(v, dt.datetime):
        return v.astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%S")
    if isinstance(v, decimal.Decimal):
        return format(v.normalize(), "f")
    return "" if v is None else v


with psycopg.connect(os.environ["REPORT_DATABASE_URL"]) as db:
    db.execute("SET timezone = 'UTC'")
    views = [r[0] for r in db.execute("""SELECT viewname FROM pg_views WHERE schemaname = 'report'
        AND viewname <> 'daily_service' ORDER BY 1""")]
    key_of_message = dict(db.execute("SELECT message_id, reference FROM report.fact_message").fetchall())
    kept = {r[0] for r in db.execute("SELECT reference FROM report.fact_request ORDER BY reference DESC LIMIT %s", (STEP_REQUESTS,))}
    kept |= {r[0] for r in db.execute("SELECT reference FROM report.fact_message WHERE state = 'PARKED'")}
    for view in views:
        cur = db.execute(f"SELECT * FROM report.{view}")  # noqa: S608 - names come from the catalogue
        names = [c.name for c in cur.description]
        rows = 0
        with open(out / f"{view}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(names)
            for row in cur:
                r = dict(zip(names, row, strict=True))
                key = r.get("reference") or key_of_message.get(r.get("message_id"))
                if view == "fact_step" and key not in kept:
                    continue
                if key and view.startswith("fact_"):
                    r = {k: v - shift(key) if isinstance(v, dt.datetime | dt.date) else v for k, v in r.items()}
                w.writerow([text(v) for v in r.values()])
                rows += 1
        print(f"{view}: {rows:,} rows")
