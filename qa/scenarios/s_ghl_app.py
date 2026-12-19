"""ghl-app (AI Visibility Tracker): OAuth install against the fake GHL, signed Ed25519 webhooks, in-app page, run-now with fake AI."""
import json, time, urllib.parse, uuid
import qa
from conftest import fake_calls, fake_count, set_fake_mode

LOC = "qaLocApp01"
COMP = "qaCompApp01"


def G(path):
    return qa.url("ghl-app") + path


def _install(loc=LOC, comp=COMP, plan="qa-plan-pro"):
    r = qa.call("GET", G("/oauth/callback?code=" + urllib.parse.quote(f"qa-code:Location:{loc}:{comp}")))
    assert r.status == 302, r.text
    body = json.dumps({"type": "INSTALL", "webhookId": "wh-" + uuid.uuid4().hex[:10], "locationId": loc, "companyId": comp, "planId": plan, "name": "QA Plumbing Co"}).encode()
    w = qa.call("POST", G("/webhooks/ghl"), body=body, headers=qa.ghl_webhook_headers(body))
    assert w.status == 200, w.text
    return r


def test_ghlapp_01_health_features():
    r = qa.call("GET", G("/health"))
    j = r.json()
    assert r.status == 200 and j["ok"] is True and "features" not in j       # public: ok and version only
    bearer = {"Authorization": "Bearer " + qa.read_env("ghl-app")["GHL_CRON_SECRET"]}
    f = qa.call("GET", G("/health"), headers=bearer).json()["features"]
    assert f["oauth"] == f["webhooks"] == f["openai"] == f["perplexity"] == "configured", f


def test_ghlapp_02_legal_pages():
    for p in ("/privacy", "/terms", "/support"):
        r = qa.call("GET", G(p))
        assert r.status == 200 and b"QA Publisher" in r.body, p
    assert qa.call("GET", G("/")).status == 200                              # the landing page
    for p in ("/robots.txt", "/sitemap.xml", "/llms.txt", "/favicon.ico"):
        assert qa.call("GET", G(p)).status == 200, p


def test_ghlapp_03_oauth_errors():
    assert qa.call("GET", G("/oauth/callback")).status == 400
    r = qa.call("GET", G("/oauth/callback?code=garbage"))
    assert r.status == 502 and b"The install did not finish" in r.body and b"garbage" not in r.body


def test_ghlapp_04_webhook_signature_rules():
    body = json.dumps({"type": "INSTALL", "webhookId": "x", "locationId": "nope"}).encode()
    assert qa.call("POST", G("/webhooks/ghl"), body=body).status == 401
    assert qa.call("POST", G("/webhooks/ghl"), body=body, headers={"X-GHL-Signature": "AAAA"}).status == 401
    h = qa.ghl_webhook_headers(body)
    assert qa.call("POST", G("/webhooks/ghl"), body=body + b" ", headers=h).status == 401     # tampered body
    assert qa.call("POST", G("/webhooks/ghl"), body=b"x" * 200000, headers=h).status == 413


def test_ghlapp_05_install_then_webhook_duplicate():
    _install()
    body = json.dumps({"type": "INSTALL", "webhookId": "wh-dup-1", "locationId": LOC, "companyId": COMP, "planId": "qa-plan-pro"}).encode()
    h = qa.ghl_webhook_headers(body)
    a, b = qa.call("POST", G("/webhooks/ghl"), body=body, headers=h), qa.call("POST", G("/webhooks/ghl"), body=body, headers=h)
    assert a.status == b.status == 200


def test_ghlapp_06_page_needs_context():
    r = qa.call("GET", G("/page"))
    assert r.status == 200 and b"Open this page from inside" in r.body
    r = qa.call("GET", G("/page?context=" + urllib.parse.quote("U2FsdGVkX19forged")))
    assert b"Open this page from inside" in r.body
    assert qa.call("POST", G("/page/run"), json_body={"context": "forged"}).status == 401
    assert qa.call("POST", G("/page/prompts"), json_body={"context": "forged", "prompts": ["a"]}).status == 401
    for p in ("/page/static/page.css", "/page/static/page.js", "/page/static/logo-64.png"):
        assert qa.call("GET", G(p)).status == 200, p


def test_ghlapp_07_prompts_validation_and_run_now_with_fake_ai():
    _install()
    ctx = qa.ghl_context(LOC)
    bad = qa.call("POST", G("/page/prompts"), json_body={"context": ctx, "prompts": "notalist"})
    assert bad.status == 400
    too_long = qa.call("POST", G("/page/prompts"), json_body={"context": ctx, "prompts": ["x" * 400]})
    assert too_long.status == 400
    ok = qa.call("POST", G("/page/prompts"), json_body={"context": ctx, "prompts": ["best plumber in Raleigh", "emergency plumber in Raleigh"]})
    assert ok.status == 200 and ok.json()["count"] == 2
    n0 = fake_count()
    run = qa.call("POST", G("/page/run"), json_body={"context": ctx})
    assert run.status == 202, run.text
    time.sleep(2)
    vendors = {c["vendor"] for c in fake_calls(n0)}
    assert {"openai", "gemini", "anthropic", "perplexity"} <= vendors, vendors
    again = qa.call("POST", G("/page/run"), json_body={"context": ctx})
    assert again.status == 429, "second run-now the same day must be refused: %s" % again.status


def test_ghlapp_08_page_renders_results():
    _install()
    ctx = qa.ghl_context(LOC)
    v = qa.call("POST", G("/page/view"), json_body={"context": ctx})
    assert v.status == 200 and b"<svg" in v.body or b"chart" in v.body.lower() or b"mention" in v.body.lower(), v.text[:300]


def test_ghlapp_09_cron_tick_secret():
    assert qa.call("POST", G("/cron/tick")).status == 401
    assert qa.call("POST", G("/cron/tick"), headers={"X-Cron-Secret": "wrong"}).status == 401
    r = qa.call("POST", G("/cron/tick"), headers={"X-Cron-Secret": qa.read_env("ghl-app")["GHL_CRON_SECRET"]}, timeout=120)
    assert r.status == 200, r.text


def test_ghlapp_10_vendor_errors_do_not_crash_run():
    loc = "qaLocApp02"
    _install(loc, "qaCompApp02")
    ctx = qa.ghl_context(loc)
    qa.call("POST", G("/page/prompts"), json_body={"context": ctx, "prompts": ["best plumber in Raleigh"]})
    set_fake_mode("error500")
    r = qa.call("POST", G("/page/run"), json_body={"context": ctx})
    assert r.status in (202, 409, 429), r.status
    time.sleep(1)
    assert qa.call("GET", G("/health")).status == 200
    set_fake_mode("ok")


def test_ghlapp_11_uninstall_webhook():
    loc = "qaLocApp03"
    _install(loc, "qaCompApp03")
    body = json.dumps({"type": "UNINSTALL", "webhookId": "wh-un-" + uuid.uuid4().hex[:6], "locationId": loc, "companyId": "qaCompApp03"}).encode()
    assert qa.call("POST", G("/webhooks/ghl"), body=body, headers=qa.ghl_webhook_headers(body)).status == 200
    r = qa.call("POST", G("/page/run"), json_body={"context": qa.ghl_context(loc)})
    assert r.status == 404, "uninstalled location can still run: %s" % r.status
