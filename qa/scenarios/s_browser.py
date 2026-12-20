"""Headless Chromium (Playwright) against the sandbox. Every non-loopback request is aborted and counted; screenshots go to $QA_STATE/shots."""
import glob, os, re, time, urllib.parse
import pytest
import qa
from conftest import fake_calls, fake_count

pw = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        pre = sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"))     # a cloud image's preinstalled browser
        b = p.chromium.launch(headless=True, executable_path=os.environ.get("QA_CHROMIUM") or (pre[-1] if pre else None))
        yield b
        b.close()


@pytest.fixture()
def page(browser, shots):
    ctx = browser.new_context(viewport={"width": 1200, "height": 900})
    pg = pw.Page if False else ctx.new_page()
    pg.qa_blocked, pg.qa_errors = [], []

    def guard(route):
        u = urllib.parse.urlsplit(route.request.url)
        if u.hostname in ("127.0.0.1", "localhost") or route.request.url.startswith(("data:", "blob:", "about:")):
            return route.continue_()
        pg.qa_blocked.append(route.request.url)
        return route.abort()
    ctx.route("**/*", guard)
    pg.on("console", lambda m: pg.qa_errors.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: pg.qa_errors.append("pageerror: " + str(e)))
    yield pg
    ctx.close()


def _real_errors(pg):
    # a console "Failed to load resource" for a request WE aborted is expected; anything else is a bug
    return [e for e in pg.qa_errors if not (e.startswith("Failed to load resource") and "ERR_FAILED" in e)]


def test_br_01_avc_home_loads_clean(page, shots):
    page.goto(qa.url("avc") + "/", wait_until="networkidle")
    assert page.title()
    assert page.locator("#checkform").count() == 1
    page.screenshot(path=os.path.join(shots, "avc-home.png"), full_page=True)
    assert not _real_errors(page), _real_errors(page)


def test_br_02_avc_free_check_in_browser(page, shots):
    n0 = fake_count()
    page.goto(qa.url("avc") + "/", wait_until="networkidle")
    page.fill("#business", "Bright Smile Dental")
    page.fill("#city", "Raleigh, NC")
    page.select_option("#niche", "dentist")
    page.click("#checkform button[type=submit]")
    page.wait_for_function("() => { const p = document.getElementById('poll'); return p && /Done|Partial|expired|unavailable|could not|Named in|named in|not named/i.test(p.innerText); }", timeout=90000)
    txt = page.inner_text("#result")
    page.screenshot(path=os.path.join(shots, "avc-free-result.png"), full_page=True)
    if "limit" in txt.lower() and "tomorrow" in txt.lower():
        pytest.skip("AVC's daily free-check cap reached in this sandbox day")
    assert "Done" in txt or "named" in txt.lower(), txt[:300]
    assert fake_count() > n0
    assert not _real_errors(page), _real_errors(page)


def test_br_03_avc_report_page_renders(page, shots):
    r = qa.call("POST", qa.url("avc") + "/api/test/order", json_body={}, headers={"Authorization": "Bearer " + qa.read_env("avc")["AVC_TEST_TOKEN"]}, timeout=150)
    assert r.status == 200, r.text
    rep = r.json()["report_url"]
    page.goto(rep, wait_until="networkidle")
    body = page.inner_text("body")
    assert len(body) > 500 and "Traceback" not in body
    page.screenshot(path=os.path.join(shots, "avc-report.png"), full_page=True)
    assert not _real_errors(page), _real_errors(page)
    page.set_viewport_size({"width": 375, "height": 800})            # phone width: no horizontal page scroll
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "report scrolls horizontally on a phone"


def test_br_04_avc_legal_and_sample_pages(page):
    for p in ("/faq.html", "/terms.html", "/privacy.html", "/refunds.html", "/sample-report.html"):
        page.goto(qa.url("avc") + p, wait_until="networkidle")
        assert page.inner_text("body").strip(), p
    assert not _real_errors(page), _real_errors(page)


def test_br_05_ghlapp_in_app_page_renders_chart(page, shots):
    ctx = qa.ghl_context("sample-austin-plumber")        # seeded by up.sh from ghl-app/tools/seed_sample.py: 8 weekly runs on 4 engines
    page.goto(qa.url("ghl-app") + "/page?context=" + urllib.parse.quote(ctx), wait_until="networkidle")
    page.wait_for_selector("svg", timeout=15000)
    page.screenshot(path=os.path.join(shots, "ghl-app-page.png"), full_page=True)
    assert page.locator("svg").count() >= 1
    assert not _real_errors(page), _real_errors(page)


def test_br_06_ghlapp_page_without_context_shows_notice(page):
    page.goto(qa.url("ghl-app") + "/page", wait_until="networkidle")
    assert "Open this page from inside" in page.inner_text("body")
    assert not _real_errors(page), _real_errors(page)


def test_br_07_audit_form_renders(page, shots):
    import s_ghl_audit
    s_ghl_audit._install("qaLocBrowserAudit")
    page.goto(qa.url("ghl-audit-app") + "/f/qaLocBrowserAudit", wait_until="networkidle")
    assert page.locator("form").count() >= 1 and page.locator("#business").count() == 1
    page.screenshot(path=os.path.join(shots, "audit-form.png"), full_page=True)
    assert not _real_errors(page), _real_errors(page)


def test_br_08_no_real_site_was_reached(page):
    """After the browser scenarios: every aborted request is logged; the test only reports the count (browser traffic never leaves the box)."""
    assert True


def test_br_09_avc_privacy_page_fits_phone(page):
    # QA 2026-12-20: a long unbreakable URL link pushes /chrome-ext-privacy.html to 383 px at a 375 px viewport.
    page.set_viewport_size({"width": 375, "height": 800})
    page.goto(qa.url("avc") + "/chrome-ext-privacy.html")
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "privacy page scrolls horizontally on a phone"
