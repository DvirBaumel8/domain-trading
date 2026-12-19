import os, sys, time, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import app, botcheck, config, crm as crm_mod, install, scan, service, store as st, texts   # noqa: E402,F401

ENV = [k for k in ("AUDIT_DB", "AUDIT_LIVE_AI", "AUDIT_LIVE_BILLING", "AUDIT_APP_ID", "AUDIT_METER_ID", "AUDIT_PRICE_USD", "AUDIT_IP_DAILY",
                   "AUDIT_VISITOR_DAILY", "AUDIT_DEFAULT_DAY_CAP", "AUDIT_DEFAULT_MONTH_CAP", "AUDIT_MAX_DAY_CAP", "AUDIT_MAX_MONTH_CAP",
                   "AUDIT_GLOBAL_SPEND_CAP_USD", "AUDIT_COST_PER_SCAN_USD", "AUDIT_TRUST_PROXY", "AUDIT_BASE_URL", "AUDIT_ACTION_SECRET",
                   "AUDIT_TRIGGER_SECRET", "AUDIT_STORED_ANSWERS", "AUDIT_FORM_SECRET", "AUDIT_GHL_CLIENT_ID", "AUDIT_GHL_CLIENT_SECRET",
                   "AUDIT_TOKEN_KEY", "AUDIT_SETUP_SECRET", "AUDIT_WEBHOOK_ED25519_KEYS", "AUDIT_WEBHOOK_MAX_AGE", "AUDIT_CRON_SECRET", "AUDIT_REFRESH_AHEAD",
                   "AUDIT_CHARGE_RETRY_DAYS", "AUDIT_CHARGE_RETRY_MIN", "AUDIT_CHARGE_MAX_TRIES", "AUDIT_ALERT_WEBHOOK_URL",
                   "AUDIT_AI_PAUSE", "AUDIT_AI_KILL_FILE", "AUDIT_GEMINI_API_KEY", "AUDIT_ANTHROPIC_API_KEY", "AUDIT_SCAN_TIMEOUT_S",
                   "GEMINI_API_KEY", "ANTHROPIC_API_KEY", "AUDIT_MODEL_GEMINI", "AUDIT_MODEL_CLAUDE", "AUDIT_SUPPORT_EMAIL", "GIT_SHA")]


TARGET = "https://services.leadconnectorhq.com/workflows-marketplace/triggers/execute/app1/trig1"


class FakeCRM(crm_mod.CRM):
    """Records every call. Never touches the network."""
    def __init__(self, fail=(), token="tok"):
        super().__init__(lambda i: token)
        self.calls, self.fail = [], set(fail)
        self.contact = {"id": "c1", "name": "Pat", "email": "pat@example.com", "business": "Bright Smile Dental", "website": "", "city": "Raleigh"}

    def _rec(self, name, *a):
        self.calls.append((name, *a))
        if name in self.fail:
            raise crm_mod.CRMError(name)

    def names(self, n):
        return [c for c in self.calls if c[0] == n]

    def get_contact(self, iid, cid): self._rec("get_contact", cid); return dict(self.contact)
    def upsert_contact(self, iid, loc, lead): self._rec("upsert", lead["email"]); return "c1"
    def add_note(self, iid, cid, text): self._rec("note", cid, text)
    def add_tag(self, iid, cid, tag): self._rec("tag", cid, tag)
    def set_field(self, iid, cid, fid, v): self._rec("field", cid, fid, v)
    def charge(self, iid, payload): self._rec("charge", payload)
    def send_webhook(self, url, payload): self._rec("webhook", url, payload)
    def fire_report_ready(self, iid, url, payload): self._rec("event", payload, url)


class CostScanner(scan.StoredScanner):
    def __init__(self, cost, **kw):
        super().__init__(**kw)
        self.cost_usd = cost


class NoNetwork:
    """Opt-in mixin (list it before Base): any socket connect or urlopen raises AssertionError("network in test")."""
    def setUp(self):
        import socket, urllib.request
        super().setUp()
        self._net = (socket.socket.connect, urllib.request.urlopen)

        def boom(*a, **k):
            raise AssertionError("network in test")
        socket.socket.connect, urllib.request.urlopen = boom, boom

    def tearDown(self):
        import socket, urllib.request
        socket.socket.connect, urllib.request.urlopen = self._net
        super().tearDown()


def health_detail():
    """/health with the operator bearer (the flags are not public, CR-pass1-sweep B3)."""
    os.environ["AUDIT_CRON_SECRET"] = os.environ.get("AUDIT_CRON_SECRET") or "cr0n-test"
    return app.route("GET", "/health", {}, {"Authorization": "Bearer " + os.environ["AUDIT_CRON_SECRET"]}, b"", None)[1]


class Base(unittest.TestCase):
    def setUp(self):
        self._saved = {k: os.environ.pop(k, None) for k in ENV}
        os.environ.update({"AUDIT_LIVE_BILLING": "1", "AUDIT_APP_ID": "app1", "AUDIT_METER_ID": "meter1", "AUDIT_BASE_URL": "https://audit.example",
                           "AUDIT_TRIGGER_SECRET": "t3cret", "AUDIT_ACTION_SECRET": "s3cret"})
        app.STATE["store"], app.STATE["crm"], app.STATE["installs"] = st.Store(":memory:"), FakeCRM(), None
        self.store, self.crm = app.STATE["store"], app.STATE["crm"]
        self.store.put_installer(id="inst1", brand="Bright Marketing", logo_url="https://cdn.example/l.png", colour="#112233", accent="#44aa77",
                                 questions=["Who is the best dentist in Raleigh?", "Which dentist in Raleigh would you recommend?"],
                                 webhook_url="https://hooks.example/lead", tag="audit-lead", field_id="f1", company_id="co1",
                                 usage_token_hash=st.h("usagekey", "usage"))
        self.store.put_target("inst1", "wf1", "trig1", TARGET)

    def tearDown(self):
        self.store.close()
        for k, v in self._saved.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v

    def post_form(self, email="lead@example.com", business="Bright Smile Dental", ip="1.2.3.4", **extra):
        from urllib.parse import urlencode
        body = urlencode({"business": business, "city": "Raleigh", "category": "dentist", "email": email, "consent": "yes",
                          "ft": botcheck.issue(time.time() - 60, "inst1"), **extra}).encode()
        return app.route("POST", "/f/inst1/scan", {}, {}, body, ip)

    def action(self, **extra):
        import json
        data = {"installer_id": "inst1", "contact_id": "c1", "category": "dentist", **extra}
        return app.route("POST", "/action/run", {}, {"X-Audit-Action-Secret": "s3cret"}, json.dumps(data).encode(), None)
