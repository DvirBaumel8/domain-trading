"""ghl-audit-app (AI Visibility Prospect Audit): install via fake OAuth, signed setup page, one scan, charge posted to the fake GHL."""
import json, re, time, urllib.parse, uuid
import qa

LOC = "qaLocAudit01"


def U(path):
    return qa.url("ghl-audit-app") + path


def _install(loc=LOC):
    r = qa.call("GET", U("/oauth/callback?code=" + urllib.parse.quote(f"qa-code:Location:{loc}:qaCompAudit")))
    assert r.status == 302, r.text
    return r.headers.get("Location", "")


def _charges():
    return qa.call("GET", qa.url("fakes") + "/__qa/charges").json()["charges"]


def _scan(loc, business="Bright Smile Dental", email=None):
    form = qa.call("GET", U("/f/" + loc))
    assert form.status == 200, form.text[:200]
    ft = re.search(r'name="ft" value="([^"]+)"', form.text).group(1)
    time.sleep(4.5)       # the form refuses submissions younger than 4 seconds
    return qa.call("POST", U("/f/%s/scan" % loc), form={"ft": ft, "business": business, "website": "", "city": "Raleigh", "category": "dentist",
                                                      "email": email or f"lead-{uuid.uuid4().hex[:6]}@example.com", "name": "Pat", "fax": "", "consent": "yes"}, timeout=90)


def test_audit_01_health_ai_off():
    pub = qa.call("GET", U("/health")).json()
    assert pub["ok"] and "live_ai" not in pub, "public /health shows no flags"
    bearer = {"Authorization": "Bearer " + qa.read_env("ghl-audit-app")["AUDIT_CRON_SECRET"]}
    j = qa.call("GET", U("/health"), headers=bearer).json()
    assert j["ok"] and j["live_ai"] is False, "live AI must be off in the sandbox"


def test_audit_02_oauth_errors_and_setup_link():
    assert qa.call("GET", U("/oauth/callback")).status == 400
    assert qa.call("GET", U("/oauth/callback?code=garbage")).status == 502
    loc = _install()
    assert "/setup/" + LOC in loc
    page = qa.call("GET", loc.replace(qa.url("ghl-audit-app"), U("")))
    assert page.status == 200 and b"Connected" in page.body
    bad = qa.call("GET", U("/setup/%s?k=deadbeef" % LOC))
    assert bad.status == 404


def test_audit_03_unsigned_and_bad_webhooks():
    body = json.dumps({"type": "UNINSTALL", "webhookId": "x", "locationId": "qaLocAuditX", "timestamp": int(time.time())}).encode()
    assert qa.call("POST", U("/webhooks/ghl"), body=body).status == 401
    assert qa.call("POST", U("/webhooks/ghl"), body=body, headers={"X-GHL-Signature": "AAAA"}).status == 401
    stale = json.dumps({"type": "UNINSTALL", "webhookId": "old-1", "locationId": "qaLocAuditX", "timestamp": int(time.time()) - 7200}).encode()
    assert qa.call("POST", U("/webhooks/ghl"), body=stale, headers=qa.ghl_webhook_headers(stale)).status == 400


def test_audit_04_scan_delivers_and_charges_once():
    _install()
    before = len(_charges())
    r = _scan(LOC)
    assert r.status == 200, r.text[:300]
    ch = _charges()
    assert len(ch) == before + 1, "one completed scan must post exactly one charge"
    c = ch[-1]
    assert c["locationId"] == LOC and c["units"] == 1 and c["appId"] == "qa-fake-app-id" and c["meterId"] == "qa-fake-meter-id" and c["eventId"]


def test_audit_05_form_bot_checks():
    _install()
    form = qa.call("GET", U("/f/" + LOC))
    ft = re.search(r'name="ft" value="([^"]+)"', form.text).group(1)
    fields = {"ft": ft, "business": "X Biz", "email": "a@example.com", "fax": "i-am-a-bot"}
    assert qa.call("POST", U("/f/%s/scan" % LOC), form=fields).status == 400
    fast = qa.call("POST", U("/f/%s/scan" % LOC), form={**fields, "fax": ""})          # too fast: form shown again, nothing runs
    assert fast.status == 400
    assert qa.call("GET", U("/f/doesNotExist")).status == 404


def test_audit_05b_form_consent_required():
    _install()
    form = qa.call("GET", U("/f/" + LOC))
    assert 'name="consent"' in form.text and 'href="/privacy"' in form.text
    ft = re.search(r'name="ft" value="([^"]+)"', form.text).group(1)
    time.sleep(4.5)
    no = qa.call("POST", U("/f/%s/scan" % LOC), form={"ft": ft, "business": "X Biz", "city": "Raleigh", "category": "dentist",
                                                     "email": "a@example.com", "fax": ""})
    assert no.status == 400, "a form post without consent must be refused"


def test_audit_06_workflow_action_secret():
    _install()
    assert qa.call("POST", U("/action/run"), json_body={}).status == 401
    assert qa.call("POST", U("/action/run"), json_body={}, headers={"X-Audit-Action-Secret": "wrong"}).status == 401
    before = len(_charges())
    r = qa.call("POST", U("/action/run"), json_body={"installer_id": LOC, "business": "Bright Smile Dental", "website": "", "city": "Raleigh",
                                                      "category": "dentist", "contact_id": "qa-contact-1"},
                headers={"X-Audit-Action-Secret": qa.read_env("ghl-audit-app")["AUDIT_ACTION_SECRET"]}, timeout=90)
    assert r.status == 200 and r.json()["ok"], r.text[:300]
    assert len(_charges()) == before + 1


def test_audit_07_report_and_usage_need_key():
    assert qa.call("GET", U("/r/nope")).status == 404
    assert qa.call("GET", U("/usage/" + LOC)).status == 404
    assert qa.call("GET", U("/usage/" + LOC + "?k=wrong")).status == 404


def test_audit_08_scheduler_and_trigger_secrets():
    assert qa.call("POST", U("/cron/tick")).status == 401
    ok = qa.call("POST", U("/cron/tick"), headers={"X-Cron-Secret": qa.read_env("ghl-audit-app")["AUDIT_CRON_SECRET"]}, timeout=60)
    assert ok.status == 200, ok.text[:200]
    assert qa.call("POST", U("/trigger/subscribe"), json_body={}).status == 401


def test_audit_09_unknown_route_and_oversize():
    assert qa.call("GET", U("/nope")).status == 404
    assert qa.call("POST", U("/action/run"), body=b"x" * 300000).status == 413
