"""CR-pass2 R1/R2, G1, G3, H9; CR-ghl-app1-landing-dynamic-engines; CR-distribution Part B; CR-pass1-sweep G4-G7: the public site around the app. Offline."""
import http.client, json, os, re, sys, unittest
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import app, config, landing, legal, page  # noqa: E402
from tests.test_base import Base  # noqa: E402
from tests.test_page import PageBase  # noqa: E402
from tests.test_whitelabel import LiveCase, banned_in  # noqa: E402

EMAIL = "support@answertrackerai.com"
LANDING_BANNED = re.compile(r"highlevel|high level|\bghl\b|sub-?account|\bagenc(y|ies)\b|\blocations?\b|\$", re.I)
SECRETISH = re.compile(r"sk-|secret|token|api[_ ]key|cost|spend|usage|not_configured|configured|GHL_|gmail", re.I)


def get(path):
    return app.ROUTES[("GET", path)](None)


def text_of(body):
    return " ".join(re.sub(r"<[^>]+>", " ", body).split())


class Fetch(LiveCase):
    def fetch(self, path, headers=None, method="GET"):
        c = http.client.HTTPConnection("127.0.0.1", self.httpd.server_address[1])
        c.request(method, path, headers=headers or {})
        r = c.getresponse()
        raw = r.read()
        out = (r.status, raw, {k.lower(): v for k, v in r.getheaders()})
        c.close()
        return out


class TestLanding(Fetch):
    def test_root_is_a_200_landing_page(self):
        status, raw, h = self.fetch("/")
        body = raw.decode()
        t = text_of(body)
        self.assertEqual(status, 200)
        self.assertEqual(h["content-type"], "text/html; charset=utf-8")
        self.assertIn("See whether ChatGPT, Gemini and Claude recommend your business.", t)
        self.assertIn('<meta name="description" content="AI Visibility Tracker checks whether ChatGPT, Gemini and Claude '
                      'name your business', body)
        self.assertNotIn("Perplexity", t.replace(legal.DISCLAIMER, ""))   # no key: Perplexity is not claimed
        self.assertIn('src="/page/static/logo-64.png"', body)
        for href in ("/privacy", "/terms", "/support"):
            self.assertIn(f'href="{href}"', body)
        self.assertIn("Questions? See Support .", t)                  # tags stripped to spaces
        self.assertIn("Free: 1 business account per company, ChatGPT and Gemini, 3 questions, checked every 2 weeks.", t)
        self.assertIn("Pro: Claude added, up to 10 questions, checked weekly.", t)
        self.assertIn("14-day Pro trial for up to 3 business accounts per company.", t)
        for line in landing.BULLETS:
            self.assertIn(line, t)
        self.assertIsNone(LANDING_BANNED.search(body), LANDING_BANNED.search(body) and LANDING_BANNED.search(body).group(0))
        self.assertNotIn("Install", body)                       # no install button until a public listing URL exists
        self.assertNotRegex(body, r"<script|https?://(?!answertrackerai\.com/)")
        self.assertNotIn("frame-ancestors", h["content-security-policy"])

    def test_landing_names_perplexity_when_its_key_is_set(self):
        os.environ["PERPLEXITY_API_KEY"] = "pplx-x"
        status, raw, _ = self.fetch("/")
        self.assertEqual(status, 200)                           # renders without GHL_PUBLISHER_NAME
        body = raw.decode()
        t = text_of(body)
        self.assertIn("See whether ChatGPT, Gemini, Claude and Perplexity recommend your business.", t)
        self.assertIn("Pro: Claude and Perplexity added, up to 10 questions, checked weekly.", t)
        self.assertIn("checks whether ChatGPT, Gemini, Claude and Perplexity name your business", body)
        self.assertNotIn("pplx-x", body)

    def test_offer_needs_both_settings(self):
        plain = self.fetch("/")[1]
        for url, price in (("", "29"), ("https://listing.example/app", ""), ("http://listing.example/app", "29"), ("javascript:alert(1)", "29"),
                           ("https://listing.example/app", "0"), ("https://listing.example/app", "nan"), ("https://listing.example/app", "x")):
            os.environ.update(GHL_LISTING_URL=url, GHL_PRO_PRICE_USD=price)
            self.assertEqual(self.fetch("/")[1], plain, (url, price))

    def test_offer_shows_price_picture_and_button(self):
        os.environ.update(GHL_LISTING_URL='https://listing.example/app?a=1&b="2', GHL_PRO_PRICE_USD="29")
        body = self.fetch("/")[1].decode()
        self.assertEqual(body.count('href="https://listing.example/app?a=1&amp;b=&quot;2"'), 2)
        t = text_of(body)
        self.assertIn("$29 Pro, per business account per month.", t)
        self.assertIn("Sample with a made-up business and made-up numbers.", t)
        self.assertEqual(self.fetch("/page/static/sample.png")[1][:4], b"\x89PNG")
        size = open(os.path.join(page.STATIC, "sample.png"), "rb").read()[16:24]
        self.assertEqual((int.from_bytes(size[:4], "big"), int.from_bytes(size[4:], "big")), (1608, landing.SHOT_HEIGHT))

    def test_favicon_and_support_still_200(self):
        status, raw, h = self.fetch("/favicon.ico")
        self.assertEqual((status, h["content-type"]), (200, "image/png"))
        self.assertTrue(raw.startswith(b"\x89PNG"))
        os.environ["GHL_PUBLISHER_NAME"] = "AI Services Dvir"
        self.assertEqual(self.fetch("/support")[0], 200)

    def test_head_answers_like_get(self):
        for p in ("/", "/robots.txt", "/sitemap.xml", "/llms.txt"):
            status, raw, h = self.fetch(p, method="HEAD")
            self.assertEqual((status, raw), (200, b""), p)
            self.assertEqual(h["content-type"], self.fetch(p)[2]["content-type"], p)


class TestSiteFiles(Fetch):
    def test_robots(self):
        status, raw, h = self.fetch("/robots.txt")
        t = raw.decode()
        self.assertEqual((status, h["content-type"]), (200, "text/plain; charset=utf-8"))
        for p in ("/oauth/", "/page", "/api/", "/webhooks/", "/cron/", "/health"):
            self.assertIn(f"\nDisallow: {p}\n", t)
        self.assertIn("Allow: /\n", t)
        self.assertIn("Sitemap: https://answertrackerai.com/sitemap.xml", t)

    def test_robots_covers_every_non_public_route(self):
        public = {"/", "/favicon.ico", "/robots.txt", "/sitemap.xml", "/llms.txt", "/privacy", "/terms", "/support"}
        for _, path in app.ROUTES:
            if path not in public:
                self.assertTrue(any(path.startswith(d) for d in landing.DISALLOW), path)

    def test_sitemap_urls_are_200_html_pages(self):
        os.environ["GHL_PUBLISHER_NAME"] = "AI Services Dvir"
        status, raw, h = self.fetch("/sitemap.xml")
        self.assertEqual((status, h["content-type"]), (200, "application/xml; charset=utf-8"))
        ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        locs = [e.text for e in ET.fromstring(raw).iter(ns + "loc")]
        self.assertEqual(locs, ["https://answertrackerai.com" + p for p in ("/", "/support", "/privacy", "/terms")])
        for u in locs:
            s, body, hh = self.fetch(u[len("https://answertrackerai.com"):])
            self.assertEqual((s, hh["content-type"]), (200, "text/html; charset=utf-8"), u)
            self.assertNotIn("noindex", body.decode(), u)
        self.assertNotIn("/oauth/success", raw.decode())

    def test_llms_txt(self):
        for k, v in {"OPENAI_API_KEY": "sk-live-1", "GHL_CRON_SECRET": "cr0n-2", "PERPLEXITY_API_KEY": "pplx-3"}.items():
            os.environ[k] = v
        status, raw, h = self.fetch("/llms.txt")
        t = raw.decode()
        self.assertEqual((status, h["content-type"]), (200, "text/plain; charset=utf-8"))
        self.assertTrue(t.startswith("# AI Visibility Tracker\n"))
        for p in ("/support", "/privacy", "/terms"):
            self.assertIn(f"(https://answertrackerai.com{p})", t)
        self.assertIsNone(SECRETISH.search(t), SECRETISH.search(t) and SECRETISH.search(t).group(0))
        self.assertNotRegex(t.lower(), r"approved|certified|official|\$")
        self.assertIn("(ChatGPT and Gemini; Claude and Perplexity on the Pro plan)", t)   # key set: 4 engines
        self.assertEqual(banned_in(t), [])

    def test_llms_txt_engines_follow_the_perplexity_key(self):
        t = self.fetch("/llms.txt")[1].decode()
        self.assertIn("(ChatGPT and Gemini; Claude on the Pro plan)", t)                  # no key: 3 engines
        self.assertNotIn("Perplexity", t)
        os.environ["PERPLEXITY_API_KEY"] = "pplx-x"
        t = self.fetch("/llms.txt")[1].decode()
        self.assertIn("(ChatGPT and Gemini; Claude and Perplexity on the Pro plan)", t)
        self.assertNotIn("pplx-x", t)


class TestHealthAndErrors(Fetch):
    def test_public_health_is_ok_and_version_only(self):
        os.environ.update(OPENAI_API_KEY="k", GHL_CRON_SECRET="cr0n")
        status, raw, _ = self.fetch("/health")
        self.assertEqual((status, json.loads(raw)), (200, {"ok": True, "version": config.VERSION}))
        for h in ({"Authorization": "Bearer wrong"}, {"Authorization": "cr0n"}, {"X-Cron-Secret": "cr0n"}):
            self.assertNotIn("features", json.loads(self.fetch("/health", h)[1]), h)

    def test_detail_behind_the_cron_bearer(self):
        os.environ.update(OPENAI_API_KEY="k", GHL_CRON_SECRET="cr0n")
        j = json.loads(self.fetch("/health", {"Authorization": "Bearer cr0n"})[1])
        self.assertEqual(j["features"]["openai"], "configured")
        self.assertNotIn("cr0n", json.dumps(j))
        os.environ.pop("GHL_CRON_SECRET")                       # no secret set: never the detail
        self.assertNotIn("features", json.loads(self.fetch("/health", {"Authorization": "Bearer "})[1]))

    def test_browser_404_is_html_api_keeps_json(self):
        status, raw, h = self.fetch("/no-such-page-xyz", {"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"})
        body = raw.decode()
        self.assertEqual((status, h["content-type"]), (404, "text/html; charset=utf-8"))
        self.assertIn('href="/"', body)
        self.assertIn("noindex", body)
        self.assertNotIn("no-such-page-xyz", body)
        status, raw, h = self.fetch("/api/nope", {"Accept": "text/html"})
        self.assertEqual((status, json.loads(raw)["error"]["code"]), (404, "not_found"))
        status, raw, h = self.fetch("/no-such-page-xyz")
        self.assertEqual((status, json.loads(raw)["error"]["code"]), (404, "not_found"))
        self.assertEqual(self.fetch("/health", method="POST")[0], 405)


class TestLegalCopy(Base):
    """CR-pass2 G1 and H9 on /terms, /privacy, /support."""
    def setUp(self):
        super().setUp()
        os.environ["GHL_PUBLISHER_NAME"] = "AI Services Dvir"

    def text(self, path):
        return text_of(get(path)[1].body.decode())

    def test_no_perplexity_claim_while_it_cannot_run(self):
        terms, privacy = self.text("/terms"), self.text("/privacy")
        self.assertIn("a Pro plan (ChatGPT, Gemini and Claude, up to 10 prompts, checked weekly)", terms)
        self.assertNotIn("all four engines", terms)
        self.assertIn("OpenAI (ChatGPT), Google (Gemini) and Anthropic (Claude). Which of them run depends on your plan.", privacy)
        for t in (terms, privacy):
            self.assertNotIn("Perplexity", t.replace(legal.DISCLAIMER, ""))

    def test_perplexity_named_when_its_key_is_set(self):
        os.environ["PERPLEXITY_API_KEY"] = "pplx-x"
        self.assertIn("a Pro plan (ChatGPT, Gemini, Claude and Perplexity,", self.text("/terms"))
        self.assertIn("Anthropic (Claude) and Perplexity. Which of them", self.text("/privacy"))

    def test_trial_and_cancel_wording(self):
        t = self.text("/terms")
        for s in ("Every new install gets a 14-day trial of Pro features, for up to 3 business accounts per company.",
                  "When the trial ends, the account moves to the Free plan unless Pro is chosen.",
                  "You are not charged unless Pro is chosen.",
                  "The trial covers up to 3 business accounts per company (the first 3 installed).",
                  "To stop Pro, change this app's plan in your account's app settings.",
                  "Uninstalling removes the app and deletes stored data, but does not by itself stop a subscription charge made by the platform.",
                  "Plans are billed per business account"):
            self.assertIn(s, t)
        self.assertNotIn("$", t)
        self.assertNotIn("cancel at any time by uninstalling", t)

    def test_support_first_check_follows_the_switch(self):
        off = self.text("/support")
        self.assertNotIn("Plus once right after install", off)
        self.assertIn("Checks are paused right now", off)
        self.assertIn("What happens after the 14-day trial? On day 15 the account moves to the Free plan unless Pro is chosen.", off)
        os.environ["GHL_APP_ENABLED"] = "1"
        on = self.text("/support")
        self.assertIn("Plus once right after install.", on)
        self.assertNotIn("Checks are paused", on)

    def test_no_public_page_promises_a_first_check_while_paused(self):
        pages = [self.text(p) for p in ("/", "/support", "/terms", "/privacy")] + [text_of(legal.installed()[1].body.decode())]
        for t in pages:
            self.assertNotRegex(t, r"(?i)once right after install|runs automatically soon after install")

    def test_public_address(self):
        for p in ("/terms", "/privacy", "/support"):
            self.assertIn(EMAIL, self.text(p))


class TestSuccessPage(Base):
    def test_wording_and_noindex(self):                         # CR-pass1-sweep G5
        body = legal.installed()[1].body.decode()
        self.assertIn('<meta name="robots" content="noindex">', body)
        self.assertIn("If you just installed AI Visibility Tracker", body)
        self.assertNotIn("You are all set", body)
        self.assertIn("Checks are paused right now", body)      # eb7d1408 paused wording kept


class TestFirstRunStates(PageBase):
    """CR-pass2 G3: first run, trial ending, missing details. No price anywhere."""
    def test_first_run_paused(self):
        os.environ["GHL_APP_ENABLED"] = "0"
        body = self.view()
        self.assertIn("Your first check hasn't run yet", body)
        self.assertIn("Checks are paused right now.", body)
        self.assertNotIn("<tbody>", body)
        self.assertNotIn('<p class="big">-</p>', body)

    def test_first_run_on_then_results(self):
        body = self.view()
        self.assertIn("Your first check hasn't run yet", body)
        self.assertIn("When it runs, you will see for each AI assistant", body)
        self.assertIn("best plumber in Austin", body.split('<ul class="questions">')[1])
        self.save(["a prompt"])
        self.assertEqual(self.press_run()[0], 202)
        after = self.view()
        self.assertNotIn("hasn't run yet", after)
        self.assertIn("<tbody>", after)

    def trial_view(self, days_in):
        self.install("locT", plan="trial")
        inst = datetime.fromisoformat(self.store.get_location("locT")["installed_at"].replace("Z", "+00:00"))
        page.now = lambda: (inst + timedelta(days=days_in)).timestamp()
        return self.view("locT")

    def test_trial_ending_copy(self):
        msg = ("After the trial this account moves to the Free plan (ChatGPT and Gemini, 3 questions, every 2 weeks). "
               "To keep Pro, change this app&#x27;s plan in your account&#x27;s app settings.")
        self.assertIn(msg, self.trial_view(11.5))               # 3 days left
        self.assertNotIn("After the trial", self.trial_view(5))
        self.assertNotIn("$", self.trial_view(11.5))

    def test_missing_details_notice(self):
        self.assertIn(page.MISSING_DETAILS, self.view())        # the fixture has no website
        self.store.update_location("locA", "Acme Plumbing", "https://acme.example", "Austin", category="plumber")
        self.assertNotIn(page.MISSING_DETAILS, self.view())


if __name__ == "__main__":
    unittest.main()
