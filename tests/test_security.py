"""Who can do what. Each test names the attack or mistake it covers."""

import dataclasses
import time

import jwt
import psycopg
import pytest

from civicloop import security
from civicloop.api.deps import RateLimit
from civicloop.errors import Problem

EVENT = {"event": "order.started", "message_id": "message-0001", "occurred_at": "2026-12-20T10:00:00Z",
         "correlation_id": "CL-2026-001001-1", "sequence": 1}


@pytest.mark.req("NFR-05")
def test_no_token_wrong_key_expired_and_wrong_audience_are_refused(api) -> None:
    now = int(time.time())
    good = {"iss": "civicloop", "sub": "x", "aud": "api", "scope": "events:work", "iat": now, "exp": now + 60}
    key = api.world.settings.signing_key
    bad = ["", "Bearer", "Bearer nonsense", "Basic abc",
           "Bearer " + jwt.encode(good, "some-other-key-that-is-long-enough-0123456789", "HS256"),
           "Bearer " + jwt.encode(good | {"exp": now - 1}, key, "HS256"),
           "Bearer " + jwt.encode(good | {"aud": "console"}, key, "HS256"),
           "Bearer " + jwt.encode(good, None, "none")]
    for header in bad:
        r = api.http.post("/v1/events/work-orders", json=EVENT, headers={"Authorization": header})
        assert (r.status_code, r.json()["code"]) == (401, "token_invalid"), header
        assert r.headers["content-type"] == "application/problem+json"


@pytest.mark.req("NFR-05")
def test_signing_key_can_change_without_signing_everyone_out() -> None:
    old, new = "o" * 40, "n" * 40
    before = security.make_token(old, "x", "api", 5)
    assert security.read_token((new, old), before, "api")
    assert security.read_token((new, None), before, "api") is None
    assert security.read_token((new, None), security.make_token(new, "x", "api", 5), "api")


@pytest.mark.req("NFR-05")
def test_each_application_can_only_do_its_own_job(api) -> None:
    for headers, method, path in ((api.crm, "POST", "/v1/events/work-orders"), (api.work, "GET", "/v1/requests/CL-2026-001001"),
                                  (api.reader, "POST", "/v1/events/work-orders"), (api.work, "GET", "/v1/metrics/daily")):
        r = api.http.request(method, path, headers=headers, json=EVENT if method == "POST" else None)
        assert (r.status_code, r.json()["code"]) == (403, "scope_missing")


@pytest.mark.req("NFR-05")
def test_wrong_secret_and_switched_off_application(api) -> None:
    form = {"grant_type": "client_credentials", "client_id": "reader", "client_secret": "wrong-secret"}
    assert api.http.post("/oauth/token", data=form).status_code == 401
    api.db.execute("UPDATE sec.api_client SET active = false WHERE client_id = 'reader'")
    assert api.http.post("/oauth/token", data=form | {"client_secret": "test-reader-secret"}).status_code == 401


@pytest.mark.req("NFR-05")
def test_console_needs_sign_in_and_the_right_role(api, play, viewer) -> None:
    for path in ("summary", "parked", "refused", "recent", "audit", "session", "requests/x", "search?q=abc"):
        assert api.http.get(f"/console/v1/{path}").status_code == 401
    ref, _ = play.case()
    assert viewer.get(f"/console/v1/requests/{ref}").status_code == 200
    r = viewer.post(f"/console/v1/requests/{ref}/assign", json={"division": "WATER", "reason": "because"})
    assert (r.status_code, r.json()["code"]) == (403, "role_missing")


@pytest.mark.req("NFR-05")
def test_change_without_the_page_header_is_refused(api, operator) -> None:
    del operator.headers["X-CivicLoop-Request"]
    r = operator.post("/console/v1/parked/1/replay")
    assert (r.status_code, r.json()["code"]) == (403, "csrf")


@pytest.mark.req("NFR-05")
def test_session_cookie_is_protected(api) -> None:
    r = api.http.post("/console/v1/session", json={"username": "sam", "password": "test-console-password"})
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "path=/console" in cookie


@pytest.mark.req("NFR-05")
def test_account_locks_after_five_wrong_passwords(api) -> None:
    def try_(password: str) -> int:
        return api.http.post("/console/v1/session", json={"username": "sam", "password": password}).status_code

    assert [try_("wrong-password") for _ in range(5)] == [401] * 5
    assert try_("test-console-password") == 401     # right password, locked account
    api.db.execute("UPDATE sec.operator SET locked_until = now() - interval '1 second'")
    assert try_("test-console-password") == 200


@pytest.mark.req("NFR-06")
def test_switching_someone_off_ends_their_session_at_once(api, operator) -> None:
    assert operator.get("/console/v1/session").status_code == 200
    api.db.execute("UPDATE sec.operator SET active = false WHERE username = 'sam'")
    assert operator.get("/console/v1/session").status_code == 401


@pytest.mark.req("NFR-05")
def test_passwords_are_hashed_and_compared_safely() -> None:
    a, b = security.hash_secret("same-password"), security.hash_secret("same-password")
    assert a != b and security.check_secret("same-password", a) and not security.check_secret("other", a)
    assert not security.check_secret("x", "not-a-hash")


@pytest.mark.req("NFR-05")
def test_database_roles_have_least_access(urls, db) -> None:
    with psycopg.connect(urls.report, autocommit=True) as c:
        c.execute("SELECT count(*) FROM report.fact_message")
        for sql in ("SELECT * FROM core.request", "SELECT * FROM sec.operator", "DELETE FROM report.fact_page_count"):
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                c.execute(sql)
    with psycopg.connect(urls.app, autocommit=True) as c:
        for sql in ("DELETE FROM core.request", "UPDATE ref.outcome SET label = 'x'", "UPDATE sec.api_client SET secret_hash = 'x'",
                    "UPDATE sec.operator SET role = 'operator'", "DROP TABLE core.event", "DELETE FROM sec.audit"):
            with pytest.raises(psycopg.errors.InsufficientPrivilege):
                c.execute(sql)


@pytest.mark.req("NFR-05")
@pytest.mark.parametrize("change", [
    {"extra_field": 1}, {"sequence": 0}, {"sequence": "two"}, {"event": "order.exploded"}, {"message_id": "x"},
    {"occurred_at": "yesterday"}, {"occurred_at": "2026-12-20T10:00:00"}, {"correlation_id": "1 OR 1=1"}, {"note": "x" * 501}])
def test_messages_outside_the_contract_are_refused(api, change: dict) -> None:
    r = api.http.post("/v1/events/work-orders", headers=api.work, json=EVENT | change)
    assert (r.status_code, r.json()["code"]) == (422, "invalid_message")
    assert r.json()["fields"][0]["field"] == next(iter(change))


@pytest.mark.req("NFR-05")
def test_large_bodies_and_headers(api) -> None:
    r = api.http.post("/v1/events/work-orders", headers=api.work, content=b"x" * 70_000)
    assert r.status_code == 413
    ok = api.http.get("/healthz")
    assert ok.headers["x-content-type-options"] == "nosniff" and "default-src 'self'" in ok.headers["content-security-policy"]
    assert len(ok.headers["x-request-id"]) == 16


@pytest.mark.req("NFR-05")
def test_rate_limit_counts_each_caller(monkeypatch) -> None:
    clock = [100.0]
    monkeypatch.setattr("civicloop.api.deps.time.monotonic", lambda: clock[0])
    limit = RateLimit(2, 60)
    limit.check("a"), limit.check("a"), limit.check("b")
    with pytest.raises(Problem) as e:
        limit.check("a")
    assert e.value.status == 429 and e.value.extra["retry_after"] == 61
    clock[0] += 61
    limit.check("a")


@pytest.mark.req("NFR-05")
def test_simulator_controls_are_not_on_the_public_api(api) -> None:
    assert api.http.post("/control/faults", json={}).status_code in (404, 405)


@pytest.mark.req("NFR-04")
def test_database_outage_gives_a_clear_answer(api, urls) -> None:
    from fastapi.testclient import TestClient

    from civicloop.api.app import create_app
    broken = dataclasses.replace(api.world.settings, database_url="postgresql://nobody:wrong-password@127.0.0.1:1/none")
    app = create_app(broken)
    from civicloop.db import ConnectionPool
    with TestClient(app, raise_server_exceptions=False) as c:
        app.state.pool.close()
        app.state.pool = ConnectionPool(broken.database_url, min_size=0, max_size=1, open=True, timeout=0.5)
        r = c.get("/readyz")
        assert (r.status_code, r.json()["code"], r.headers["retry-after"]) == (503, "database_unavailable", "10")
        assert c.get("/healthz").status_code == 200
