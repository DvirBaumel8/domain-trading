"""CR-AVC-FREEMIUM-B2, Part C: the public $29 card. Shown only when public_on(): flag, product, link, ceiling, a valid
AIVIS_MONTHLY_EFFECTIVE and the paid runner. No network."""
from server_base import go_dest  # noqa: E402
import json, os, re
from urllib.parse import urlsplit

from monthly_base import MonthlyBase, products
import monthly, monthly_copy, discovery

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
BREAKERS = {"flag": ("AVC_MONTHLY", None), "product": ("AIVIS_MONTHLY_PRODUCT", None), "link": ("AIVIS_MONTHLY_LINK", None),
            "invalid link": ("AIVIS_MONTHLY_LINK", "https://x.example/"), "ceiling": ("AIVIS_MONTHLY_PLAN_CAP_USD", None),
            "zero ceiling": ("AIVIS_MONTHLY_PLAN_CAP_USD", "0"), "stamp": ("AIVIS_MONTHLY_EFFECTIVE", None),
            "bad stamp": ("AIVIS_MONTHLY_EFFECTIVE", "2026-13-40"), "words stamp": ("AIVIS_MONTHLY_EFFECTIVE", "yesterday"),
            "paid runner": ("AIVIS_AUTORUN", None), "flag value": ("AVC_MONTHLY", "true")}


def site(name):
    return open(os.path.join(SITE, name), "rb").read()


class Card(MonthlyBase):
    def setUp(self):
        super().setUp()
        os.environ["AIVIS_MONTHLY_EFFECTIVE"] = "2026-12-20"

    def txt(self, path):
        st, body, _ = self.call("GET", path)
        self.assertEqual(st, 200, path)
        return body.decode()

    def test_17_every_missing_piece_means_no_card_anywhere(self):
        self.assertTrue(monthly.public_on()); self.assertIs(json.loads(self.call("GET", "/health/full")[1])["monthly_public"], True)
        for name, (key, val) in BREAKERS.items():
            saved = os.environ.get(key)
            os.environ.pop(key, None)
            if val is not None:
                os.environ[key] = val
            self.assertFalse(monthly.public_on(), name)
            self.assertIs(json.loads(self.call("GET", "/health/full")[1])["monthly_public"], False, name)
            for p in ("/", "/more.html", "/llms.txt"):
                t = self.txt(p)
                self.assertNotIn("monthlycard", t, (name, p)); self.assertNotIn("payLinkMonthly", t, (name, p))
                self.assertNotIn("a month light re-check", t)
            self.assertIn("Monthly plans are not open yet", self.txt("/more.html"))
            os.environ.pop(key, None)
            if saved is not None:
                os.environ[key] = saved

    def test_18_the_card_is_in_buy_once_and_replaces_not_open_yet(self):
        t = self.txt("/")
        self.assertEqual(t.count("monthlycard"), 1)
        buy = t[t.index('<section id="buy">'):]
        self.assertIn("monthlycard", buy); self.assertLess(buy.index("pricecard"), buy.index("monthlycard"))
        self.assertEqual(t.count('href="/go/payLinkMonthly"'), 1)
        hero = t[:t.index('<section id="buy">')]
        self.assertNotIn("monthlycard", hero)
        m = self.txt("/more.html")
        self.assertEqual(m.count("monthlycard"), 1); self.assertNotIn("Monthly plans are not open yet", m)
        for page in (t, m):
            self.assertNotIn("buy.polar.sh/polar_cl_TESTONLY", page)
            self.assertEqual(len(re.findall(r'data-pay="payLinkMonthly"', page)), 0)
        scripts = re.findall(r"<script[^>]*>", t)
        os.environ.pop("AVC_MONTHLY")
        self.assertEqual(scripts, re.findall(r"<script[^>]*>", self.txt("/")))

    def test_18_the_hero_and_the_rest_of_the_home_page_are_unchanged(self):
        t = self.txt("/")
        card = monthly_copy.card_html().replace("\n", "\n")
        self.assertIn(card, t)
        self.assertEqual(t.replace("\n" + card, "", 1).count("monthlycard"), 0)
        os.environ.pop("AVC_MONTHLY")
        base = self.txt("/")
        self.assertEqual(t.replace("\n" + card, "", 1), base)

    def test_18_the_card_text_and_numbers_come_from_the_constants(self):
        from aivis.order import TIERS
        card = monthly_copy.card_html()
        self.assertIn(f"<b>${products.MONTHLY_PRICE_USD}</b> a month", card)
        self.assertIn(f"the same {TIERS['lean'][0]} questions, asked once of ChatGPT, Gemini and Claude", card)
        self.assertIn(f"with {TIERS['lean'][0] * TIERS['lean'][1]} answers per assistant", card)
        self.assertIn("$149 report", card)
        self.assertIn("It does not include a fix pack or any done-for-you work.", card)
        self.assertEqual(card.count("<a "), 3)
        self.assertEqual(self.txt("/").count(card), 1)

    def test_18_assets_and_other_pages_are_the_files_on_main(self):
        self.assertEqual(self.call("GET", "/assets/app.js")[1], site("assets/app.js"))
        on = self.call("GET", "/assets/config.js")[1]
        os.environ.pop("AVC_MONTHLY")
        self.assertEqual(on, self.call("GET", "/assets/config.js")[1])
        for p in ("/faq.html", "/reserve.html"):
            self.assertNotIn("monthlycard", self.txt(p))

    def test_18_with_tracking_and_a_valid_ref_the_href_carries_it(self):
        os.environ["AVC_TRACK"] = "1"
        for path in ("/", "/more.html"):
            self.assertIn('href="/go/payLinkMonthly?ref=abc"', self.txt(path + "?ref=abc"))
            self.assertIn('href="/go/payLinkMonthly"', self.txt(path))
            self.assertIn('href="/go/payLinkMonthly"', self.txt(path + "?ref=a%22%3E"))
        os.environ.pop("AVC_TRACK")
        self.assertIn('href="/go/payLinkMonthly"', self.txt("/?ref=abc"))

    def test_19_json_ld_sitemap_and_generated_pages_are_unchanged_and_llms_differs_by_one_line(self):
        paths = ("/sitemap.xml", "/for/plumbers", "/city", "/ai-answers/phoenix-az")
        on = {p: self.call("GET", p)[1] for p in paths + ("/llms.txt", "/")}
        os.environ["AIVIS_MONTHLY_EFFECTIVE"] = "bad"
        off = {p: self.call("GET", p)[1] for p in paths + ("/llms.txt", "/")}
        for p in paths:
            self.assertEqual(on[p], off[p], p)
        ld = lambda b: re.findall(rb'<script type="application/ld\+json">.*?</script>', b, re.S)
        self.assertEqual(ld(on["/"]), ld(off["/"])); self.assertNotIn(b"monthlycard", off["/"])
        a, b = on["/llms.txt"].decode().splitlines(), off["/llms.txt"].decode().splitlines()
        self.assertEqual(len(a), len(b))
        diff = [(x, y) for x, y in zip(a, b) if x != y]
        self.assertEqual(len(diff), 1)
        self.assertTrue(diff[0][0].endswith("the check and the reports not on sale yet; a $29 a month light re-check is on the home page"))
        self.assertTrue(diff[0][1].endswith("the check and the reports not on sale yet; monthly plans are not open yet; reserve a founding spot free at /reserve"))

    def test_20_go_link_page_carries_the_reference(self):
        os.environ["AVC_TRACK"] = "1"
        st, body, h = self.call("GET", "/go/payLinkMonthly?ref=abc")
        self.assertEqual(st, 200); self.assertNotIn("Location", h)
        self.assertEqual(go_dest(body), products.monthly_link() + "?reference_id=abc")
        self.assertEqual(urlsplit(go_dest(body)).hostname, "buy.polar.sh")
        self.assertEqual(self.call("GET", "/go/nope")[0], 404)

    def test_the_card_module_reads_no_store_and_imports_no_free_check_code(self):
        import inspect
        for mod in (monthly_copy, discovery):
            src = inspect.getsource(mod)
            for banned in ("free_caps", "free_config"):
                self.assertNotIn("import " + banned, src)
        self.assertNotIn("store", inspect.getsource(monthly_copy.card_html))
