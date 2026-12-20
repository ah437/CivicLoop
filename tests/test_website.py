"""The website in a real browser, against the real service and as a saved copy."""

import functools
import http.server
import os
import subprocess
import sys
import threading

import pytest

playwright = pytest.importorskip("playwright.sync_api")
pytestmark = pytest.mark.browser


@pytest.fixture(scope="module")
def browser():  # type: ignore[no-untyped-def]
    with playwright.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except playwright.Error:
            if os.environ.get("CI"):
                raise
            pytest.skip("no browser; run: playwright install chromium")
        yield b
        b.close()


@pytest.fixture
def page(browser):  # type: ignore[no-untyped-def]
    p = browser.new_context(viewport={"width": 1280, "height": 900}).new_page()
    p.problems = []
    p.on("pageerror", lambda e: p.problems.append(str(e)))
    yield p
    assert p.problems == []
    p.context.close()


@pytest.mark.req("FR-11")
def test_a_visitor_runs_a_cancelled_request_live(api, worker, page) -> None:
    page.goto(api.world.api)
    page.get_by_label("The crew finds nothing").check()
    page.get_by_role("button", name="Send the report").click()
    page.wait_for_selector("#message:has-text('Live run finished')", timeout=20000)
    resident = page.get_by_label("Resident copy").inner_text()
    assert "The work was not done" in resident and "report it again" in resident and "51,669" in resident
    references = page.locator(".copy .serial").all_inner_texts()
    assert len(references) == 3 and len(set(references)) == 1
    assert "BR-04" in page.get_by_label("Team copy").inner_text()


@pytest.mark.req("FR-11")
def test_phone_layout_shows_one_copy_at_a_time(api, worker, page) -> None:
    page.set_viewport_size({"width": 375, "height": 750})
    page.goto(f"{api.world.api}/?scenario=completed")
    page.get_by_role("button", name="Send the report").click()
    page.wait_for_selector("#message:has-text('finished')", timeout=20000)
    assert page.locator(".copy:visible").count() == 1
    page.get_by_role("tab", name="System").click()
    assert page.get_by_label("System copy").is_visible() and not page.get_by_label("Resident copy").is_visible()
    assert page.evaluate("() => document.documentElement.scrollWidth") <= 375


@pytest.mark.req("FR-12")
def test_operator_finds_and_replays_a_stopped_message(api, worker, eventually, page) -> None:
    api.world.records.faults.add("WORK", "rename_field", calls=1, match="Broken Rd")
    api.http.post(f"{api.world.sim}/control/cases", json={"request_type": "BIN_NOT_COLLECTED", "location": "Broken Rd"})
    eventually(lambda: api.db.execute("SELECT 1 FROM msg.outbox WHERE state = 'PARKED'").fetchone())
    page.goto(f"{api.world.api}/operations.html")
    page.get_by_label("Name").fill("sam")
    page.get_by_label("Password").fill("wrong-password")
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_selector(".problem:has-text('wrong')")
    page.get_by_label("Password").fill("test-console-password")
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_selector("text=did not save correlation_id")
    page.get_by_role("button", name="Send again").click()
    page.wait_for_selector("#result.ok")
    eventually(lambda: not api.db.execute("SELECT 1 FROM msg.outbox WHERE state <> 'SENT'").fetchone())


@pytest.mark.req("FR-14")
def test_saved_copy_works_without_the_service(tmp_path, page) -> None:
    subprocess.run([sys.executable, "scripts/build_static_site.py", str(tmp_path)], check=True)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp_path))
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}"
        page.goto(f"{base}/?scenario=wrong-division")
        page.get_by_role("button", name="Send the report").click()
        page.wait_for_selector("#message:has-text('Saved run finished')", timeout=30000)
        assert "Moved once" in page.get_by_label("Team copy").inner_text()
        page.goto(f"{base}/outcomes.html")
        page.wait_for_selector("text=Vancouver publishes a reason")
        assert "500,269" in page.inner_text("main")
        server.shutdown()


@pytest.mark.req("FR-11")
def test_wording_test_can_be_finished_in_the_browser(page, api) -> None:
    api.db.execute("TRUNCATE product.test_answer, product.test_participant")
    page.goto(f"{api.world.api}/wording-test.html")
    page.get_by_role("button", name="Start").click()
    for _ in range(4):
        page.get_by_role("button", name="I’ve read it").click()
        assert page.locator(".message-card").count() == 0      # answered from memory
        for question in ("happened", "next", "sure"):
            page.locator(f"input[name={question}]").first.check()
        page.locator("form button").click()
    page.locator("input[name=reported]").first.check()
    page.locator("input[name=seen]").last.check()
    page.get_by_role("button", name="Finish").click()
    page.get_by_text("Your answers are saved").wait_for()
    row = api.db.execute("""SELECT count(*) AS n, bool_and(p.finished_at IS NOT NULL) AS finished
        FROM product.test_answer JOIN product.test_participant p USING (participant)""").fetchone()
    assert (row["n"], row["finished"]) == (4, True)
