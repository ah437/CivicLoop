"""The figures behind the report, the outcomes page and the process comparison."""

import io
import json
import pathlib
from collections import Counter

import psycopg
import pytest

from civicloop import process_test, sample_data
from civicloop.opendata import load


@pytest.mark.req("FR-15")
def test_daily_figures_match_the_messages(api, play, one_day) -> None:
    one_day()
    [day] = [d for d in api.http.get("/v1/metrics/daily", headers=api.reader).json() if d["messages"]]
    assert day | {"date": None} == {"date": None, "messages": 4, "sent": 3, "parked": 1, "within_target": 2,
                                    "p95_seconds": 108.1, "failed_attempts": 2}


@pytest.fixture
def one_day(api, play):  # type: ignore[no-untyped-def]
    """Four messages with known timings: 1 s, 10 s, 119 s and one that stopped."""
    def make() -> None:
        play.case()
        play.case()
        ids = [r["id"] for r in api.db.execute("SELECT id FROM msg.outbox ORDER BY id")]
        for i, seconds in zip(ids[:3], (1, 10, 119), strict=True):
            api.db.execute("""UPDATE msg.outbox SET state = 'SENT', attempts = 1, created_at = t, sent_at = t + make_interval(secs => %s)
                FROM (SELECT date_trunc('day', now()) + interval '12 hours' AS t) x WHERE id = %s""", (seconds, i))
        api.db.execute("UPDATE msg.outbox SET state = 'PARKED', attempts = 2, created_at = date_trunc('day', now()) + interval '12 hours' WHERE id = %s", (ids[3],))
        for n in (1, 2):
            api.db.execute("""INSERT INTO msg.delivery_attempt (outbox_id, attempt_no, started_at, duration_ms, result, error_kind)
                VALUES (%s, %s, date_trunc('day', now()) + interval '12 hours', 5, 'RETRY', 'TIMEOUT')""", (ids[3], n))
    return make


@pytest.mark.req("FR-15")
def test_every_reporting_view_can_be_read_with_the_report_login(urls, db) -> None:
    with psycopg.connect(urls.report) as c:
        views = [r[0] for r in c.execute("SELECT viewname FROM pg_views WHERE schemaname = 'report'")]
        assert len(views) == 15
        for v in views:
            c.execute(f"SELECT * FROM report.{v} LIMIT 1")


@pytest.mark.req("FR-15")
def test_process_comparison_uses_the_same_cases_for_both_rule_sets(urls, db) -> None:
    process_test.run(db, 500, 311)
    rows = db.execute("SELECT case_no, count(DISTINCT path) AS paths, count(*) AS n FROM lab.process_case GROUP BY 1").fetchall()
    assert len(rows) == 500 and all((r["paths"], r["n"]) == (1, 2) for r in rows)
    kept = {r["rule_set"]: r["n"] for r in db.execute(
        "SELECT rule_set, count(*) FILTER (WHERE reference_kept AND reason_given) AS n FROM lab.process_case GROUP BY 1")}
    paths = Counter(p for _, p, _ in process_test.cases(500, 311))
    assert kept == {"PROPOSED": 500, "CURRENT": paths["STRAIGHT"]}


@pytest.mark.req("FR-15")
def test_sample_answers_are_marked_and_the_project_log_loads(urls, db) -> None:
    sample_data.load(db)
    assert db.execute("SELECT DISTINCT data_class FROM product.test_answer").fetchall() == [{"data_class": "SAMPLE"}]
    log = json.loads(pathlib.Path("docs/product/project-log.json").read_text(encoding="utf-8"))
    assert db.execute("SELECT count(*) AS n FROM report.dim_decision").fetchone()["n"] == len(log["decisions"])


@pytest.mark.req("FR-16")
def test_open_data_files_load_and_match_the_published_totals(api) -> None:
    load.load_folder(api.db, "data")
    assert load.load_folder(api.db, "data") == ["Toronto: already loaded", "Vancouver: already loaded"]
    t = api.http.get("/public/v1/open-data/toronto").json()
    status = {r["name"]: r["requests"] for r in t["by_status"]}
    assert status == {"Completed": 392653, "Cancelled": 51669, "In Progress": 22047, "New": 16816, "Closed": 10167, "Unknown": 6917}
    assert sum(status.values()) == t["source"]["row_count"] == 500269
    reasons = {r["name"] for r in api.http.get("/public/v1/open-data/vancouver").json()["by_reason"]}
    assert "Issue not found or inaccessible" in reasons


@pytest.mark.req("FR-16")
def test_a_changed_data_file_is_refused(db, tmp_path) -> None:
    source = pathlib.Path("data")
    (tmp_path / "sources.json").write_text(json.dumps([json.loads((source / "sources.json").read_text())[1]]))
    (tmp_path / "vancouver_sample.csv").write_text((source / "vancouver_sample.csv").read_text().replace(",4\n", ",5\n", 1))
    with pytest.raises(ValueError, match="does not match"):
        load.load_folder(db, str(tmp_path))


@pytest.mark.req("FR-16")
def test_counting_keeps_no_address_or_date() -> None:
    raw = io.StringIO("created_at,status,postal_fsa,request_type,division\n2025-01-01,New,M4G,Pothole,Roads\n2025-01-02,New,M5V,Pothole,Roads\n")
    out = io.StringIO()
    assert load.count("toronto", raw, out) == 2
    assert out.getvalue().splitlines() == ["division,request_type,status,closure_reason,requests", "Roads,Pothole,New,,2"]


@pytest.mark.req("FR-16")
def test_ward_map_adds_up_to_the_city_file() -> None:
    data = json.loads(pathlib.Path("web/assets/wards.json").read_text(encoding="utf-8"))
    assert len(data["wards"]) == 25
    for key, total in (("requests", 500269), ("cancelled", 51669)):
        assert sum(w[key] for w in data["wards"]) + data["no_ward"][key] == total
