"""White-label checks: no HighLevel-family word in anything a user can receive, and the frame-ancestors rule."""
import glob, http.client, json, os, re, sys, threading, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import app, config, oauth, page, runs  # noqa: E402
from tests.test_page import PageBase, SECRET  # noqa: E402
from test_oauth import OAuthCase  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

# The one banned-word list (case-insensitive; "High Level" with any space also counts).
BANNED = (r"high\s*level", r"\bghl\b", r"leadconnector", r"msgsndr")
BANNED_RE = re.compile("|".join(BANNED), re.I)


def banned_in(text):
    return [m.group(0) for m in BANNED_RE.finditer(text)]


class TestMatcher(unittest.TestCase):
    def test_catches(self):
        for s in ("HighLevel", "highlevel", "GoHighLevel", "GHL", "High Level", "LeadConnector", "msgsndr",
                  "a GHL account", "ghl-app"):
            self.assertTrue(banned_in(s), s)

    def test_ignores_unrelated(self):
        for s in ("ghost", "highlight", "high quality level", "GHL_SHARED_SECRET", "leadership"):
            self.assertEqual(banned_in(s), [], s)


class LiveCase(PageBase):
    def setUp(self):
        super().setUp()
        self.httpd = app.http.server.ThreadingHTTPServer(("127.0.0.1", 0), app.H)
        t = threading.Thread(target=lambda: self.httpd.serve_forever(poll_interval=0.05), daemon=True)
        t.start()
        self.addCleanup(t.join, 5)
        self.addCleanup(self.httpd.server_close)
        self.addCleanup(self.httpd.shutdown)

    def call(self, method, path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.httpd.server_address[1])
        data = json.dumps(body).encode() if body is not None else None
        c.request(method, path, body=data, headers={"Content-Type": "application/json"} if data else {})
        r = c.getresponse()
        raw = r.read().decode()
        headers = r.getheaders()
        c.close()
        return r.status, raw, headers

    def assertClean(self, label, status_body_headers):
        status, body, headers = status_body_headers
        self.assertEqual(banned_in(body), [], f"{label} body")
        for k, v in headers:
            self.assertEqual(banned_in(k + ": " + v), [], f"{label} header {k}")
        return status, body, headers


class TestRenderedOutput(LiveCase):
    def test_public_routes(self):
        for path in ("/", "/page", "/page?context=garbage", "/privacy", "/terms", "/support", "/oauth/success", "/health",
                     "/page/static/page.js", "/page/static/page.css"):
            self.assertClean("GET " + path, self.call("GET", path))
        self.assertClean("404", self.call("GET", "/nope"))
        self.assertClean("405", self.call("GET", "/page/run"))
        self.assertClean("405 post", self.call("POST", "/health"))

    def test_fragments_trial_with_and_without_results(self):
        self.install("trialLoc", plan="trial")
        body = {"context": self.tok("trialLoc")}
        st, html_, _ = self.assertClean("trial, no results", self.call("POST", "/page/view", body))
        self.assertEqual(st, 200)
        self.call("POST", "/page/prompts", {"context": self.tok("trialLoc"), "prompts": ["best plumber"]})
        self.assertEqual(self.call("POST", "/page/run", body)[0], 202)
        st, html_, _ = self.assertClean("trial, with results", self.call("POST", "/page/view", body))
        self.assertIn("Rival One", html_)

    def test_page_errors(self):
        self.assertEqual(self.assertClean("no context view", self.call("POST", "/page/view", {}))[0], 401)
        for p in ("/page/prompts", "/page/run"):
            st, body, _ = self.assertClean("no context " + p, self.call("POST", p, {}))
            self.assertEqual(st, 401)
            self.assertEqual(json.loads(body)["error"]["code"], "not_embedded")
        ghost = {"context": self.tok("ghost")}
        self.assertEqual(self.assertClean("not installed run", self.call("POST", "/page/run", ghost))[0], 404)
        self.assertEqual(self.assertClean("not installed prompts",
                                          self.call("POST", "/page/prompts", {**ghost, "prompts": ["x"]}))[0], 404)
        self.assertClean("bad prompts", self.call("POST", "/page/prompts", {"context": self.tok(), "prompts": "x"}))
        self.assertClean("too many", self.call("POST", "/page/prompts", {"context": self.tok(), "prompts": ["a"] * 11}))
        self.assertClean("too long", self.call("POST", "/page/prompts", {"context": self.tok(), "prompts": ["a" * 999]}))
        self.save(["x"])
        os.environ["GHL_PER_LOCATION_CAP_USD"] = "0"
        self.assertEqual(self.assertClean("cap reached", self.call("POST", "/page/run", {"context": self.tok()}))[0], 429)
        del os.environ["GHL_PER_LOCATION_CAP_USD"]
        os.environ.pop("OPENAI_API_KEY")
        self.assertEqual(self.assertClean("no engines", self.call("POST", "/page/run", {"context": self.tok()}))[0], 409)
        self.assertClean("no prompts", self.call("POST", "/page/run", {"context": self.tok("locB")}))


class TestOAuthBodies(OAuthCase):
    def test_callback_failures_and_success(self):
        cases = [oauth.handle_callback(_Req())]
        self.responses = [("/oauth/token", 400, {"error": "bad"})]
        cases.append(self.callback())
        self.responses = [("/oauth/token", 200, self.token(userType="Weird"))]
        cases.append(self.callback())
        cases.append(oauth.handle_success(None))
        os.environ.pop("GHL_CLIENT_ID")
        cases.append(self.callback())
        for status, body in cases:
            self.assertEqual(banned_in(json.dumps(body)), [], str(body))
        self.assertEqual(cases[1][0], 502)


class _Req:
    query, body, headers = {}, b"", {}


class TestFiles(unittest.TestCase):
    def test_static_and_listing_files(self):
        files = (glob.glob(os.path.join(ROOT, "static", "*")) + glob.glob(os.path.join(ROOT, "listing", "assets", "*.svg"))
                 + [os.path.join(ROOT, "listing", "LISTING.md"), os.path.join(ROOT, "SCOPES.md")])
        self.assertGreaterEqual(len(files), 8)
        bad = []
        for f in files:
            with open(f, "rb") as fh:                    # binary too (the logo PNGs): scan as latin-1 text
                for n, line in enumerate(fh.read().decode("latin-1").splitlines(), 1):
                    for w in banned_in(line):
                        bad.append(f"{os.path.relpath(f, ROOT)}:{n}: {w}")
        self.assertEqual(bad, [])

    def test_listing_type_and_disclaimer(self):
        with open(os.path.join(ROOT, "listing", "LISTING.md"), encoding="utf-8") as f:
            self.assertIn("**Type:** White-label app", f.read())
        import legal
        self.assertEqual(legal.DISCLAIMER, "This app is not affiliated with or endorsed by OpenAI, Google, Anthropic or Perplexity.")


AGENCY_RE = re.compile(r"\bagenc(y|ies)\b", re.I)


def agency_in(text):
    return [m.group(0) for m in AGENCY_RE.finditer(text)]


class TestNoAgencyWording(LiveCase):
    def test_matcher(self):
        for s in ("agency", "Agency", "AGENCY", "agencies", "per agency."):
            self.assertTrue(agency_in(s), s)
        for s in ("agent", "agenda", "emergency"):
            self.assertEqual(agency_in(s), [], s)

    def check(self, label, resp):
        status, body, headers = resp
        self.assertEqual(agency_in(body), [], f"{label} body")
        self.assertEqual(banned_in(body), [], f"{label} banned body")
        for k, v in headers:
            self.assertEqual(agency_in(k + ": " + v), [], f"{label} header {k}")
        return status, body

    def test_public_routes(self):
        for path in ("/", "/page", "/page?context=garbage", "/privacy", "/terms", "/support", "/oauth/success", "/health",
                     "/page/static/page.js", "/page/static/page.css", "/nope"):
            self.check("GET " + path, self.call("GET", path))
        self.check("405", self.call("GET", "/page/run"))
        self.check("405 post", self.call("POST", "/health"))

    def test_limit_fragments_and_errors(self):
        seen = set()
        for i in range(5):                                  # same agency: the oldest fit, the rest are over the limit
            self.install(f"free{i}", plan="free")
            self.install(f"trial{i}", plan="trial")
        for loc in [f"free{i}" for i in range(5)] + [f"trial{i}" for i in range(5)]:
            body = {"context": self.tok(loc)}
            _, html_ = self.check("view " + loc, self.call("POST", "/page/view", body))
            for marker in ("free-trial limit", "Free plan covers"):
                if marker in html_:
                    seen.add(marker)
            st, raw = self.check("run " + loc, self.call("POST", "/page/run", body))
            if st == 403:
                seen.add(json.loads(raw)["error"]["code"])
        self.assertEqual(seen, {"free-trial limit", "Free plan covers", "free_limit", "trial_limit"})
        for key in ("trial_limit", "free_limit"):
            self.assertEqual(agency_in(page.RUN_MESSAGES[key][1]), [], key)

    def test_trial_and_pro_fragments(self):
        self.install("trialLoc", plan="trial")
        body = {"context": self.tok("trialLoc")}
        self.check("trial, no results", self.call("POST", "/page/view", body))
        self.call("POST", "/page/prompts", {"context": self.tok("trialLoc"), "prompts": ["best plumber"]})
        self.call("POST", "/page/run", body)
        self.check("trial, results", self.call("POST", "/page/view", body))
        self.install("proLoc", plan="paid")
        pro = {"context": self.tok("proLoc")}
        self.call("POST", "/page/prompts", {**pro, "prompts": ["best plumber"]})
        self.call("POST", "/page/run", pro)
        self.check("pro, results", self.call("POST", "/page/view", pro))

    def test_listing_files(self):
        files = glob.glob(os.path.join(ROOT, "listing", "assets", "*")) + [os.path.join(ROOT, "listing", "LISTING.md")]
        self.assertGreaterEqual(len(files), 5)
        for f in files:
            with open(f, "rb") as fh:
                self.assertEqual(agency_in(fh.read().decode("latin-1")), [], os.path.relpath(f, ROOT))


class TestFrameAncestors(LiveCase):
    def csp(self, path="/page"):
        _, _, headers = self.call("GET", path)
        return dict(headers)

    def test_default(self):
        h = self.csp()
        self.assertIn("frame-ancestors https:", h["Content-Security-Policy"])
        self.assertTrue(h["Content-Security-Policy"].endswith("frame-ancestors https:"))

    def test_override(self):
        os.environ["GHL_FRAME_ANCESTORS"] = "'self'  https://app.example.com https://*.agency.test"
        self.assertTrue(self.csp()["Content-Security-Policy"].endswith(
            "frame-ancestors 'self' https://app.example.com https://*.agency.test"))

    def test_invalid_override_falls_back(self):
        for bad in ("*", "https://a.test; script-src *", "https://a.test\nX: y", "https://a.test 'unsafe-inline'",
                    "'UNSAFE-eval'", "https://a.test\nhttps://b.test"):
            os.environ["GHL_FRAME_ANCESTORS"] = bad
            self.assertEqual(config.frame_ancestors(), "https:", repr(bad))
            self.assertTrue(self.csp()["Content-Security-Policy"].endswith("frame-ancestors https:"), repr(bad))
        os.environ["GHL_FRAME_ANCESTORS"] = "https://a.test *"
        self.assertEqual(config.frame_ancestors(), "https:")

    def test_fragments_use_it_legal_pages_do_not(self):
        os.environ["GHL_FRAME_ANCESTORS"] = "'self'"
        st, r = page.handle_view(type("R", (), {"query": {}, "body": json.dumps({"context": self.tok()}).encode()})())
        self.assertIn("frame-ancestors 'self'", r.headers["Content-Security-Policy"])
        for p in ("/privacy", "/terms", "/support"):
            self.assertNotIn("frame-ancestors", self.csp(p)["Content-Security-Policy"])

    def test_no_x_frame_options_no_cookies_safe_headers(self):
        self.save(["x"])
        ctx = {"context": self.tok()}
        responses = [self.call("GET", "/page"), self.call("GET", f"/page?context={self.tok()}"),
                     self.call("GET", "/page/static/page.js"), self.call("GET", "/page/static/page.css"),
                     self.call("POST", "/page/view", ctx), self.call("POST", "/page/view", {}),
                     self.call("POST", "/page/prompts", {**ctx, "prompts": ["y"]}), self.call("POST", "/page/prompts", {}),
                     self.call("POST", "/page/run", ctx), self.call("POST", "/page/run", {})]
        for st, _, headers in responses:
            names = [k.lower() for k, _ in headers]
            self.assertNotIn("set-cookie", names)
            self.assertNotIn("x-frame-options", names)
            h = dict(headers)
            self.assertEqual(h["Cache-Control"], "no-store")
            self.assertEqual(h["Referrer-Policy"], "no-referrer")
            self.assertEqual(h["X-Content-Type-Options"], "nosniff")
            self.assertIn("default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'",
                          h["Content-Security-Policy"])

    def test_state_changing_calls_need_a_context(self):
        for p in ("/page/prompts", "/page/run", "/page/view"):
            for body in ({}, {"context": ""}, {"context": "garbage"}, {"context": self.tok(secret="other")}):
                self.assertEqual(self.call("POST", p, {**body, "prompts": ["x"]})[0], 401, (p, body))

    def test_script_only_accepts_parent_messages(self):
        with open(os.path.join(ROOT, "static", "page.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn("e.source !== window.parent", js)
        self.assertIn('"REQUEST_USER_DATA"', js)


if __name__ == "__main__":
    unittest.main()
