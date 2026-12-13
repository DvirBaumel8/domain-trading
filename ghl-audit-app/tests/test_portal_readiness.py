"""CR-GHL-APP2-PORTAL-READINESS: action envelope, sample label, public pages, neutral brand. Offline."""
import hashlib, json, os, re

import install, service, texts
from livescan import LiveScanner
from tests.base import Base, NoNetwork, app, config
from tests.test_livescan import FakeOpener

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "..", "docs", "requests", "assets", "ghl-app2-legal-2026-12-10")
FORBIDDEN = re.compile(r"highlevel|high level|\bghl\b|sub-?account|agenc|location|leadconnector", re.I)
EMAIL = "support@example.com"        # the test env value; production sets AUDIT_SUPPORT_EMAIL
APPROVED_EMAIL = b"dvir.domains@gmail.com"   # the address in the approved copy in docs/requests/assets
SECRET = {"X-Audit-Action-Secret": "s3cret"}


class TestEnvelope(NoNetwork, Base):
    def env(self, body, headers=SECRET):
        return app.route("POST", "/action/run", {}, headers, json.dumps(body).encode(), None)

    def good(self):
        return {"data": {"category": "dentist"}, "extras": {"locationId": "inst1", "contactId": "c1", "workflowId": "w"},
                "meta": {"key": "k", "version": "1"}}

    def test_envelope_same_as_flat(self):
        s1, flat = self.action()
        n1, t1 = self.crm.names("note")[0][2], self.crm.names("tag")[0][2]
        self.crm.calls.clear()
        s2, env = self.env(self.good())
        self.assertEqual((s1, s2, flat["score"]), (200, 200, env["score"]))
        n2 = self.crm.names("note")[0][2]
        self.assertEqual(re.sub(r"/r/\S+", "", n1), re.sub(r"/r/\S+", "", n2))
        self.assertEqual(t1, self.crm.names("tag")[0][2])
        self.assertEqual(len(self.crm.names("event")), 1)

    def test_extras_without_location_is_422(self):
        for bad in ({"contactId": "c1"}, {"locationId": "inst1"}, {"locationId": 5, "contactId": "c1"}, {"locationId": "", "contactId": "c1"}):
            b = self.good(); b["extras"] = bad
            self.assertEqual(self.env(b)[0], 422)
        self.assertEqual(self.crm.calls, [])
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM scans").fetchone()[0], 0)

    def test_bad_shapes_are_400(self):
        for b in ({"data": [], "extras": {"locationId": "inst1", "contactId": "c1"}}, {"data": {}, "extras": []}, []):
            self.assertEqual(self.env(b)[0], 400)
        self.assertEqual(self.crm.calls, [])

    def test_flat_and_secret(self):
        self.assertEqual(self.action()[0], 200)
        self.assertEqual(self.env(self.good(), {})[0], 401)
        self.assertEqual(self.env(self.good(), {"X-Audit-Action-Secret": "wrong"})[0], 401)


class TestSample(NoNetwork, Base):
    def report(self, out):
        row = self.store.scan(out["scan_id"])
        return app.route("GET", f"/r/{out['scan_id']}", {"k": [row["report_token"]]}, {}, b"", None)[1].body.decode()

    def test_stored_mode_labelled(self):
        status, page = self.post_form()
        self.assertIn(texts.SAMPLE_NOTE, page.body.decode())
        self.assertIn(texts.SAMPLE_NOTE, app.route("GET", "/f/inst1", {}, {}, b"", None)[1].body.decode())
        self.assertIn(texts.SAMPLE_NOTE, self.crm.names("note")[0][2])
        url = re.search(r"https://audit.example(/r/\S+)", self.crm.names("note")[0][2]).group(1)
        path, q = url.split("?k=")
        self.assertIn(texts.SAMPLE_NOTE, app.route("GET", path, {"k": [q]}, {}, b"", None)[1].body.decode())
        self.assertIs(self.crm.names("webhook")[0][2]["sample"], True)
        self.assertIs(self.crm.names("event")[0][1]["sample"], True)
        self.assertNotIn(texts.SOURCE_NOTE, page.body.decode())

    def test_live_not_labelled(self):
        os.environ.update({"AUDIT_LIVE_AI": "1", "AUDIT_GEMINI_API_KEY": "test-key-not-real-A"})
        out = service.run_scan(self.store, self.crm, "inst1", "form", {"business": "Bright Smile Dental", "city": "Raleigh", "category": "dentist",
                                                                        "email": "lead@example.com"}, scanner=LiveScanner(config.get(), opener=FakeOpener()))
        self.assertTrue(out["ok"])
        self.assertNotIn(texts.SAMPLE_NOTE, self.report(out))
        self.assertNotIn(texts.SAMPLE_NOTE, self.crm.names("note")[0][2])
        self.assertIs(self.crm.names("webhook")[0][2]["sample"], False)
        self.assertIs(self.crm.names("event")[0][1]["sample"], False)
        self.assertNotIn(texts.SAMPLE_NOTE, app.route("GET", "/f/inst1", {}, {}, b"", None)[1].body.decode())

    def test_note_text(self):
        self.assertIsNone(FORBIDDEN.search(texts.SAMPLE_NOTE))


class TestPages(NoNetwork, Base):
    def get(self, path):
        return app.route("GET", path, {}, {}, b"", None)

    def test_pages(self):
        for name in ("privacy", "terms", "support"):
            status, page = self.get("/" + name)
            self.assertEqual(status, 200)
            raw = page.body
            with open(os.path.join(ASSETS, name + ".html"), "rb") as f:
                self.assertEqual(raw, f.read().replace(APPROVED_EMAIL, EMAIL.encode()))     # the approved copy, word for word
            with open(os.path.join(HERE, "..", "static", name + ".html"), "rb") as f:
                self.assertEqual(raw, f.read().replace(b"{{SUPPORT_EMAIL}}", EMAIL.encode()))
            text = raw.decode()
            self.assertIn(EMAIL, text)
            self.assertIsNone(FORBIDDEN.search(text), FORBIDDEN.search(text) and FORBIDDEN.search(text).group(0))
            self.assertEqual(page.headers["Content-Type"], "text/html; charset=utf-8")
            self.assertEqual(page.headers["Cache-Control"], "public, max-age=300")
            self.assertEqual(page.headers["X-Content-Type-Options"], "nosniff")
            self.assertIn("default-src 'none'", page.headers["Content-Security-Policy"])
            self.assertNotIn("frame-ancestors", page.headers["Content-Security-Policy"])
        self.assertIn("$0.99", self.get("/terms")[1].body.decode())

    def test_pages_hashes(self):
        """The page templates (address placeholder included) are pinned; test_pages ties them to the approved copy."""
        want = {"privacy": "1613f918a709b0339b65f9ebbadbb10d3756c36a3f4d5dad582de1d3e8dbd96e",
                "terms": "11df52379f3fa94ddba99e0641e80182d36d52a1a4b2e116ca2ba2669f357895",
                "support": "65d879019c72adc9ba57f6bf45fc12c90a3cd15b7e6c6521a8ea193f23012531"}
        for n, digest in want.items():
            with open(os.path.join(HERE, "..", "static", n + ".html"), "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), digest)

    def test_no_support_address_is_a_503_and_no_page(self):
        os.environ.pop("AUDIT_SUPPORT_EMAIL", None)
        for name in ("privacy", "terms", "support"):
            status, page = self.get("/" + name)
            self.assertEqual(status, 503)
            self.assertNotIn(b"{{", page.body)

    def test_root_redirects(self):
        status, page = self.get("/")
        self.assertEqual((status, page.location), (302, "/support"))


class TestBrand(NoNetwork, Base):
    def test_fallback_neutral(self):
        i = install.Installs.__new__(install.Installs)
        def boom(*a, **k): raise OSError("x")
        i.http = boom
        self.assertEqual(i._brand("loc1", "t"), "Your business")
        i.http = lambda *a, **k: (500, {})
        self.assertEqual(i._brand("loc1", "t"), "Your business")
        self.assertIsNone(FORBIDDEN.search("Your business"))
