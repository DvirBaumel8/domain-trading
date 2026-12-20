import os, re, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from tests.test_base import Base
import app, legal

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LISTING = os.path.join(ROOT, "listing")
DISCLAIMER = "This app is not affiliated with or endorsed by OpenAI, Google, Anthropic or Perplexity."
NAME, EMAIL = "AI Services Dvir", "support@answertrackerai.com"     # the address is fixed in code (CR-pass2 H9)
PATHS = ("/privacy", "/terms", "/support")
SECRETS = {"GHL_CLIENT_SECRET": "sek-client-1", "GHL_SHARED_SECRET": "sek-shared-2", "OPENAI_API_KEY": "sk-sek-3",
           "ANTHROPIC_API_KEY": "sk-ant-sek-4", "PERPLEXITY_API_KEY": "pplx-sek-5", "GHL_TOKEN_KEY": "sek-tokkey-6",
           "GHL_CRON_SECRET": "sek-cron-7", "DATABASE_URL": "postgres://u:sek-db-8@h/d"}
# "chatgpt" is allowed since issue B: the listing names ChatGPT. "agency" is not (plans are per company).
BANNED = ("sub-account", "subaccount", "location", "partner", "official", "endorsed")
BRAND_FILES = re.compile(r"(highlevel|gohighlevel|ghl|leadconnector)[-_ ]?(logo|icon|brand)", re.I)


def get(path):
    status, payload = app.ROUTES[("GET", path)](None)
    return status, payload


class Configured(Base):
    def setUp(self):
        super().setUp()
        os.environ.update(GHL_PUBLISHER_NAME=NAME)


def read(*p):
    with open(os.path.join(LISTING, *p), encoding="utf-8") as f:
        return f.read()


def user_facing_texts():
    out = {"LISTING.md": read("LISTING.md")}
    for p in PATHS:
        out[p] = get(p)[1].body.decode()
    for n in sorted(os.listdir(os.path.join(LISTING, "assets"))):
        out["assets/" + n] = read("assets", n)
    return out


def strip_allowed(t):
    t = t.replace("not affiliated with or endorsed by", "")
    t = t.replace("locations.readonly", "").replace("location_id", "")
    return re.sub(r"/oauth/(installedLocations|locationToken)", "", t)


class TestPages(Configured):
    def test_routes_200_html(self):
        for p in PATHS:
            status, r = get(p)
            self.assertEqual(status, 200, p)
            self.assertTrue(r.content_type.startswith("text/html"), p)
            self.assertIn("nosniff", r.headers["X-Content-Type-Options"])
            self.assertNotIn("frame-ancestors", r.headers["Content-Security-Policy"])

    def test_get_only(self):
        for p in PATHS:
            self.assertNotIn(("POST", p), app.ROUTES)

    def test_no_banned_words(self):
        for name, t in user_facing_texts().items():
            low = strip_allowed(t).lower()
            for w in BANNED:
                self.assertNotIn(w, low, f"{w!r} in {name}")
            self.assertIsNone(BRAND_FILES.search(t), name)
        self.assertFalse([n for n in os.listdir(os.path.join(LISTING, "assets")) if BRAND_FILES.search(n)])

    def test_disclaimer_and_identity(self):
        self.assertIn(DISCLAIMER, read("LISTING.md"))
        self.assertIn(NAME, read("LISTING.md"))
        self.assertIn("Email: " + EMAIL + ".", read("LISTING.md"))   # the company address; never a personal one
        self.assertNotIn("gmail", read("LISTING.md").lower())
        body = get("/support")[1].body.decode()
        self.assertIn(DISCLAIMER, body)
        self.assertIn(EMAIL, body)
        self.assertIn(NAME, get("/privacy")[1].body.decode())
        for p in PATHS:
            self.assertIn(DISCLAIMER, get(p)[1].body.decode())

    def test_terms_billing_unit_is_company(self):
        body = get("/terms")[1].body.decode()
        self.assertIn("per company", body)
        self.assertNotIn("per agency", body)
        self.assertIn("Plans are billed per business account, through the platform you installed the app from.", body)

    def test_pricing_line_and_no_founding(self):
        t = read("LISTING.md")
        for w in ("Free:** 1 business account per company", "**Pro:** all four engines", "14-day trial of Pro features",
                  "INTERNAL, delete before pasting: Pro price: set in the Marketplace pricing form (planned $29 per business account per month)"):
            self.assertIn(w, t)
        self.assertNotIn("$49", t)
        self.assertEqual(t.count("$"), 1)                  # the one internal price line
        self.assertNotIn("founding", t.lower())

    def test_no_secrets(self):
        for k, v in SECRETS.items():
            os.environ[k] = v
        for p in PATHS:
            body = get(p)[1].body.decode()
            for v in SECRETS.values():
                self.assertNotIn(v, body)
            self.assertIsNone(re.search(r"sk-[A-Za-z0-9]{8,}|-----BEGIN", body))
        for t in user_facing_texts().values():
            for v in SECRETS.values():
                self.assertNotIn(v, t)

    def test_privacy_states_real_retention(self):
        import store
        body = get("/privacy")[1].body.decode()
        self.assertIn(f"latest {store.KEEP_RUNS} runs per engine", body)
        self.assertIn(f"{store.MAX_EXCERPT} characters", body)


def served_text(path):
    """Tags stripped, each whitespace run one space: the source line wrap and the mailto markup do not matter."""
    return " ".join(re.sub(r"<[^>]+>", "", get(path)[1].body.decode()).split())


class TestSupportAndBilling(Configured):
    def test_support_wording(self):
        t = served_text("/support")
        self.assertEqual(t.count("answers every message, and the first response comes within 24 hours"), 1)
        self.assertEqual(t.count("Email " + EMAIL + "."), 1)
        self.assertNotIn("itself", t)

    def test_terms_billing_section(self):
        t = served_text("/terms")
        para = ("Billing and refunds Payments for the app are handled by the platform you subscribed on. "
                "For a billing question or refund request, email " + EMAIL + ".")
        self.assertIn(para, t)
        self.assertLess(t.index("Billing and refunds"), t.index("Changes and contact"))

    def test_address_is_fixed_not_from_env(self):
        os.environ["GHL_SUPPORT_EMAIL"] = "someone@example.com"            # an old env value is ignored
        for p in PATHS + ("/oauth/success",):
            raw = (legal.installed() if p == "/oauth/success" else get(p))[1].body.decode()
            self.assertNotIn("someone@example.com", raw, p)
            self.assertNotIn("gmail", raw.lower(), p)
        for p in PATHS:
            self.assertIn(f'href="mailto:{EMAIL}"', get(p)[1].body.decode(), p)


class TestEscaping(Configured):
    def test_values_are_escaped(self):
        os.environ["GHL_PUBLISHER_NAME"] = 'Tom & "Jerry" Co'
        body = get("/terms")[1].body.decode()
        self.assertIn("Tom &amp; &quot;Jerry&quot; Co", body)
        self.assertNotIn('Tom & "Jerry"', body)

    def test_unusable_values_are_503(self):
        for name in ("<b>x", "", "a\nb"):
            os.environ.update(GHL_PUBLISHER_NAME=name)
            self.assertEqual(get("/support")[0], 503, name)


def detail():
    """/health with the operator bearer (the feature list is not public, CR-pass1-sweep G6)."""
    os.environ["GHL_CRON_SECRET"] = "cr0n"
    return app.health(type("R", (), {"headers": {"Authorization": "Bearer cr0n"}})())[1]


class TestFailClosed(Base):
    def check(self, env):
        import config
        os.environ["GHL_APP_ENABLED"] = "1"
        os.environ.update(env)
        self.assertEqual(config.status("legal"), "not_configured")
        for p in PATHS:
            status, r = get(p)
            body = r.body.decode()
            self.assertEqual(status, 503, p)
            self.assertNotIn("_PLACEHOLDER", body)
            self.assertNotIn("<b>", body)
        h = detail()
        self.assertEqual(h["features"]["legal"], "not_configured")
        self.assertTrue(h["ok"])

    def test_both_missing(self):
        self.check({})

    def test_name_missing(self):
        self.check({"GHL_SUPPORT_EMAIL": EMAIL})

    def test_configured_status(self):
        import config
        os.environ.update(GHL_PUBLISHER_NAME=NAME)
        self.assertEqual(config.status("legal"), "configured")
        self.assertEqual(detail()["features"]["legal"], "configured")

    def test_no_code_defaults(self):
        import config
        c = config.get()
        self.assertEqual(c["GHL_PUBLISHER_NAME"], "")
        self.assertNotIn("GHL_SUPPORT_EMAIL", c)
        self.assertEqual(config.SUPPORT_EMAIL, EMAIL)


class TestTrialCap(Configured):
    """CR-ghl-app1-risk-g1-g2-g3 (G2): every 14-day trial promise carries the per-company trial cap (runs._trial_allowed)."""
    CAP = "The trial covers up to 3 business accounts per company (the first 3 installed)."

    def test_terms_success_and_listing_state_the_cap(self):
        import config
        self.assertEqual(config.get()["GHL_TRIAL_MAX_LOCATIONS"], 3)       # LISTING.md states the default
        self.assertIn(self.CAP, get("/terms")[1].body.decode())
        self.assertIn(self.CAP, legal.installed()[1].body.decode())
        t = read("LISTING.md")
        self.assertIn(self.CAP, t)
        for line in t.splitlines():
            if "14-day trial" in line:
                self.assertIn("3 business accounts per company", line)

    def test_pages_follow_the_config_value(self):
        os.environ["GHL_TRIAL_MAX_LOCATIONS"] = "5"
        self.assertIn("up to 5 business accounts per company (the first 5 installed)", get("/terms")[1].body.decode())
        self.assertIn("up to 5 business accounts per company", legal.installed()[1].body.decode())
        os.environ["GHL_TRIAL_MAX_LOCATIONS"] = "1"
        self.assertIn("up to 1 business account per company (the first one installed)", legal.installed()[1].body.decode())


class TestNoPlaceholderLeak(Configured):
    """Fails if `_PLACEHOLDER` can reach any public output."""

    def test_public_output(self):
        texts = user_facing_texts()
        texts["/"] = get("/")[1].body.decode()
        for combo in ({}, {"GHL_PUBLISHER_NAME": ""}, {"GHL_SUPPORT_EMAIL": ""}):
            os.environ.update(combo)
            for p in PATHS:
                status, r = get(p)
                texts[f"{p} {combo}"] = r.body.decode() + repr(r.headers)
        for name, t in texts.items():
            self.assertNotIn("_PLACEHOLDER", t, name)


class TestChecklist(unittest.TestCase):
    HEADINGS = ("1 1.1 1.2 2 2.1 2.2 2.3 2.4 2.5 3 3.1 3.2 4 4.1 5 5.1 5.2 5.3 5.4 6 6.1 6.2 6.3 6.4 7 8 9 10").split()

    def test_all_sections(self):
        t = read("REVIEW-CHECKLIST.md")
        for h in self.HEADINGS:
            self.assertRegex(t, rf"(?m)^#{{2,3}} {re.escape(h)}\.? ", h)
        for w in ("Loom", "placeholder", "verified HTTPS domain", "redirect URL"):
            self.assertIn(w, t)
        for n in ("icon.svg", "screenshot-1.svg", "screenshot-2.svg", "screenshot-3.svg"):
            self.assertTrue(os.path.exists(os.path.join(LISTING, "assets", n)), n)


if __name__ == "__main__":
    unittest.main()


class TestProductName(Configured):
    def test_one_name_in_every_page(self):
        import page, oauth, json
        pages = {p: get(p)[1].body.decode() for p in PATHS}
        for p, t in pages.items():
            self.assertNotIn("AI Answer Tracker", t, p)
            self.assertIn("AI Visibility Tracker", t, p)
        self.assertNotIn("AI Answer Tracker", page._shell(""))
        self.assertIn("<title>AI Visibility Tracker</title>", page._shell(""))
        body = oauth.handle_success(None)[1].body.decode()
        self.assertNotIn("AI Answer Tracker", body)
        self.assertIn("AI Visibility Tracker", body)
        for word in BANNED:                                 # the listing wording rule holds on the next-steps page too
            self.assertNotIn(word, strip_allowed(body).lower())

    def test_support_run_now_wording(self):
        t = re.sub(r"\s+", " ", get("/support")[1].body.decode())
        self.assertIn("Run now is available once per day (UTC) while usage is within limits", t)
        self.assertNotIn("every 24 hours", t)

    def test_listing_run_now_wording(self):                  # CR-ghl-app1-listing-utc-cap-fix: the listing says what runs.py does
        t = read("LISTING.md")
        self.assertNotIn("every 24 hours", t)
        self.assertIn("Press Run now for another one (once per day (UTC)).", t)
