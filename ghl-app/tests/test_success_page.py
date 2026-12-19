"""CR-ghl-app1-post-install-onboarding-2026-12-18: GET /oauth/success is a static HTML next-steps page."""
import io, json, logging, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import oauth, page  # noqa: E402
from test_oauth import OAuthCase, Req  # noqa: E402
from tests.test_whitelabel import LiveCase, banned_in  # noqa: E402

DISCLAIMER = "This app is not affiliated with or endorsed by OpenAI, Google, Anthropic or Perplexity."


def text_of(body):
    return " ".join(re.sub(r"<[^>]+>", " ", body).split())


class TestSuccessHandler(OAuthCase):
    def test_1_html_not_json(self):
        status, r = oauth.handle_success(Req())
        self.assertEqual(status, 200)
        self.assertIsInstance(r, page.Html)
        self.assertTrue(r.content_type.startswith("text/html"))
        body = r.body.decode()
        with self.assertRaises(ValueError):
            json.loads(body)
        self.assertTrue(body.startswith("<!doctype html>"))
        self.assertIn('name="viewport"', body)

    def test_2_content(self):
        os.environ["GHL_APP_ENABLED"] = "1"
        body = oauth.handle_success(Req())[1].body.decode()
        t = text_of(body)
        self.assertIn("If you just installed AI Visibility Tracker, it is now in your CRM account.", t)
        self.assertIn('<meta name="robots" content="noindex">', body)
        self.assertIn("Next steps", t)
        self.assertEqual(body.count("<li>"), 5)
        for s in ("Open the app from the menu of your business account", "Review the business name and city",
                  "Save prompts", "Run now", "once per day (UTC)", "runs automatically soon after install",
                  "14-day trial", DISCLAIMER):
            self.assertIn(s, t)
        for href in ("/support", "/privacy", "/terms"):
            self.assertIn(f'href="{href}"', body)
        self.assertNotIn('<a href="/page', body)               # /page only works inside the CRM
        self.assertNotRegex(t.lower(), r"\bedit (your )?business|instantly|guarantee|rank")
        self.assertEqual(banned_in(body), [])
        self.assertNotRegex(body, r"<script|https?://|@import|<img")   # static: no external or inline script, font or image

    def test_2b_switch_off_promises_no_check(self):
        os.environ["GHL_APP_ENABLED"] = "0"
        body = oauth.handle_success(Req())[1].body.decode()
        t = text_of(body)
        self.assertEqual(body.count("<li>"), 4)
        self.assertIn("Checks are paused right now", t)
        self.assertNotIn("runs automatically soon after install", t)
        self.assertNotIn("Checks also run on a schedule", t)
        self.assertIn("14-day trial", t)

    def test_3_callback_still_redirects(self):
        self.responses = [("/oauth/token", 200, self.token())]
        self.assertEqual(self.callback()[1]["location"], "/oauth/success")
        self.responses = [
            ("/oauth/token", 200, self.token(userType="Company", locationId=None, access_token="CO-AT")),
            ("installedLocations", 200, {"locations": [{"_id": "a"}]}),
            ("locationToken", 200, {"access_token": "LT-a", "refresh_token": "LR-a", "expires_in": 3600}),
        ]
        status, body = self.callback()
        self.assertEqual((status, body["location"]), (302, "/oauth/success"))

    def test_5_callback_errors_are_html(self):           # CR-pass1-sweep G4: one small HTML page, nothing echoed
        import legal
        status, r = oauth.handle_callback(Req())
        self.assertEqual(status, 400)
        self.assertIn(legal.INSTALL_ERRORS["missing_code"], r.body.decode())
        self.responses = [("/oauth/token", 400, {"error": "bad"})]
        status, r = self.callback("the-code-xyz")
        self.assertEqual(status, 502)
        self.assertIn(legal.INSTALL_ERRORS["oauth_failed"], r.body.decode())
        os.environ.pop("GHL_CLIENT_ID")
        status, r = self.callback("the-code-xyz")
        body = r.body.decode()
        self.assertEqual(status, 503)
        self.assertIn(legal.INSTALL_ERRORS["not_configured"], body)
        self.assertTrue(r.content_type.startswith("text/html"))
        self.assertIn('<meta name="robots" content="noindex">', body)
        self.assertIn('href="/support"', body)
        self.assertNotIn("the-code-xyz", body)
        self.assertEqual(r.headers["Cache-Control"], "no-store")


class TestSuccessLive(LiveCase):
    def test_4_query_never_echoed_or_logged(self):
        stream = io.StringIO()
        h = logging.StreamHandler(stream)
        root = logging.getLogger()
        old = root.level
        root.setLevel(logging.DEBUG)
        root.addHandler(h)
        self.addCleanup(lambda: (root.removeHandler(h), root.setLevel(old)))
        plain = self.call("GET", "/oauth/success")
        status, body, headers = self.call("GET", "/oauth/success?code=SECRET123&state=XYZ&locationId=LOC987")
        self.assertEqual((status, body), (plain[0], plain[1]))
        hd = dict(headers)
        self.assertTrue(hd["Content-Type"].startswith("text/html"))
        self.assertEqual(hd["X-Content-Type-Options"], "nosniff")
        self.assertEqual(hd["Cache-Control"], "no-store")
        self.assertIn("default-src 'none'", hd["Content-Security-Policy"])
        for v in ("SECRET123", "XYZ", "LOC987"):
            self.assertNotIn(v, body)
            self.assertNotIn(v, json.dumps(headers))
            self.assertNotIn(v, stream.getvalue())
