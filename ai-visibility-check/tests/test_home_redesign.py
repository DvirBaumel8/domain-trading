"""Home page redesign (4 Dec 2026): the city parser, one checkout link on the home page, preview mode,
the new /more.html and /faq.html pages, and the files that must not change. Loopback only, no network."""
import hashlib, http.client, os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "site"))
import server_base
import server, discovery, products
from site_config import BUSINESS_ADDRESS

SITE = os.path.join(os.path.dirname(HERE), "site")
ORDER = {"business": "Acme Dental", "niche": "dentist", "email": ""}
REFUNDS_SHA256 = "e14811c2141238cbafcacd4978c3996fb96a347231aece6e1b204c182f719bbc"  # C5 comment; walk-through item 3: the $149 check only, effective 16 Dec 2026
CHECK_URL = products.PAY_LINKS["payLinkCheck"]


def city(raw):
    return server.clean({**ORDER, "city": raw})["city"]


class CityParser(unittest.TestCase):
    def test_accepted_spellings_all_give_city_comma_code(self):
        for raw, want in (("Austin, TX", "Austin, TX"), ("Austin TX", "Austin, TX"), ("Austin Texas", "Austin, TX"),
                          ("austin, tx", "Austin, TX"), ("  austin   texas  ", "Austin, TX"), ("AUSTIN,TEXAS", "Austin, TX"),
                          ("Austin, Texas", "Austin, TX"), ("Salt Lake City Utah", "Salt Lake City, UT"),
                          ("salt lake city ut", "Salt Lake City, UT"), ("Kansas City Missouri", "Kansas City, MO"),
                          ("Kansas City, Kansas", "Kansas City, KS"), ("Washington DC", "Washington, DC"),
                          ("Washington, DC", "Washington, DC"), ("washington dc", "Washington, DC"),
                          ("Washington, District of Columbia", "Washington, DC"), ("St. Louis, MO", "St. Louis, MO"),
                          ("Saint Louis Missouri", "Saint Louis, MO"), ("Columbus Ohio", "Columbus, OH"),
                          ("Honolulu HI", "Honolulu, HI")):
            self.assertEqual(city(raw), want, raw)

    def test_same_function_for_intake_and_free_check(self):
        self.assertEqual(server.parse_city("austin texas"), "Austin, TX")
        self.assertEqual(server.clean({**ORDER, "city": "austin texas"})["city"], "Austin, TX")

    def test_non_us_and_garbage_are_refused_in_plain_english(self):
        for raw in ("London, UK", "Toronto, ON", "Tel Aviv, IL", "Tel Aviv Israel", "Lagos, NY", "Austin, OH", "Austin",
                    "TX", "Texas", "", "   ", ",", ", TX", "Austin,", "12345", "Austin 78701", "<script>alert(1)</script>, TX",
                    "!!!", "Austin TX " + "x" * 80, "Paris France", "Austin, ZZ"):
            with self.assertRaises(ValueError, msg=repr(raw)) as cm:
                city(raw)
            msg = str(cm.exception)
            self.assertTrue(msg.startswith(("Please enter a city and state, like Austin, TX.", "This check covers US businesses only")), msg)
        with self.assertRaises(ValueError) as cm:
            city("Austin")
        self.assertIn("Please enter a city and state, like Austin, TX.", str(cm.exception))

    def test_no_network(self):
        # parse_city only reads the offline Census list
        self.assertEqual(server.parse_city("Honolulu hawaii"), "Honolulu, HI")


class PageBase(server_base.ServerCase):
    def setUp(self):
        self._saved = {k: os.environ.pop(k, None) for k in ("AIVIS_PREVIEW", "ADDONS_CHECKOUT", "AIVIS_REDIRECT_TO", "AIVIS_PUBLIC_BASE_URL")}
        self.addCleanup(lambda: [os.environ.__setitem__(k, v) if v is not None else os.environ.pop(k, None) for k, v in self._saved.items()])

    def get(self, path):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            c.request("GET", path)
            r = c.getresponse()
            return r.status, r.read().decode("utf-8", "replace")
        finally:
            c.close()


class HomeCheckout(PageBase):
    def test_every_149_control_has_a_static_href_and_one_link(self):
        body = self.get("/")[1]
        pays = re.findall(r'<a [^>]*data-pay="([^"]+)"[^>]*href="([^"]*)"', body)
        self.assertEqual(len(pays), 2)              # nav (desktop only) and the #buy block; the hero has none (CR-avc-redesign-analytics-v1 A1)
        self.assertEqual({k for k, _ in pays}, {"payLinkCheck"})
        self.assertEqual({h for _, h in pays}, {CHECK_URL})                    # static, so it works with JavaScript off
        self.assertEqual(len(set(re.findall(r"https://buy\.polar\.sh/\S+?(?=\")", body))), 1)
        self.assertEqual(body.count(CHECK_URL), len(pays))

    def test_the_one_price_card_is_in_buy_and_says_2_business_days(self):
        body = self.get("/")[1]
        self.assertEqual(body.count('<div class="pricecard">'), 1)
        buy = body.split('<section id="buy">', 1)[1].split("</section>", 1)[0]
        cards = [discovery.price_card_html()]          # the card holds the "What arrives & when" block (a nested div)
        self.assertIn(cards[0], buy)
        for text in ("$149</b> one-time", "Delivered within 2 business days after payment and completed intake.",
                     "Refund policy", "Secure checkout by Polar", "Get the full report", "Try the free quick check",
                     "No ranking guarantees. </b>" if False else "No ranking guarantees."):
            self.assertIn(text, cards[0])

    def test_app_js_appends_reference_id_and_wires_the_result_button(self):
        js = open(os.path.join(SITE, "assets", "app.js"), encoding="utf-8").read()
        self.assertIn('sessionStorage.getItem("aivis_ref")', js)
        self.assertIn('"reference_id="', js)
        self.assertEqual(js.count("wirePay(p)"), 2)            # done and partial results
        self.assertIn("wirePay(out)", js)                      # instant result
        # the $149 button is added on instant, done and partial only
        self.assertEqual(js.count("${payHtml()}"), 3)
        for status in ("failed", "unavailable", "unknown"):
            seg = js.split('j.status === "%s"' % status)[1].split("\n")[0]
            self.assertNotIn("payHtml", seg)

    def test_free_check_form_fields_and_no_pattern(self):
        body = self.get("/")[1]
        form = re.search(r'<form id="checkform">.*?</form>', body, re.S).group(0)
        self.assertNotIn("pattern=", form)
        visible = re.sub(r'<details class="opt">.*?</details>', "", form, flags=re.S)
        self.assertEqual(re.findall(r'<(?:input|select)[^>]*name="(\w+)"', visible), ["business", "city", "niche"])
        self.assertNotIn('name="email"', form)           # D5 (13 Dec 2026): no email field, so none is dropped silently
        self.assertNotIn("We use your email only for this request", body)
        self.assertIn("One AI model with web search is asked once, so this is a preview, not the paid report.", form)

    def test_footer_keeps_legal_links_address_and_disclaimer(self):
        body = self.get("/")[1]
        foot = body.split("<footer>")[1]
        for link in ("privacy.html", "terms.html", "refunds.html", "more.html", "faq.html", "/for/dentists"):
            self.assertIn(link, foot)
        self.assertIn(BUSINESS_ADDRESS, foot)
        self.assertIn("Not affiliated with OpenAI, Google or Anthropic", foot)
        self.assertIn("<main>", body)

    def test_no_proof_claims_or_hand_wording(self):
        text = self.get("/")[1] + self.get("/more.html")[1] + self.get("/faq.html")[1]
        self.assertNotRegex(text, r"(?i)testimonial|trusted by|award-winning|as seen (on|in)|customers say|done by hand|hand-done|done-for-you")

    def test_nav_has_the_buy_button_and_a_menu_that_needs_no_javascript(self):
        nav = re.search(r"<nav>.*?</nav>", self.get("/")[1], re.S).group(0)
        self.assertIn("Get the report — $149", nav)
        self.assertIn('<details class="menu"><summary aria-label="Menu">', nav)
        self.assertIn('href="/more.html"', nav)


class NewPages(PageBase):
    def test_served_in_sitemap_llms_and_with_scripts(self):
        for page in ("/more.html", "/faq.html"):
            st, body = self.get(page)
            self.assertEqual(st, 200)
            for s in ("assets/ref.js", "assets/app.js"):
                self.assertIn(s, body, page)
            self.assertIn(page, self.get("/sitemap.xml")[1])
            self.assertEqual(body.count("<main>"), 1)
        self.assertIn("/more.html", self.get("/llms.txt")[1])
        self.assertIn("/faq.html", self.get("/llms.txt")[1])

    def test_more_page_never_sells_an_addon(self):
        for value in ("off", None, "on"):           # ADDONS_CHECKOUT is no longer read (Polar compliance CR)
            if value is None:
                os.environ.pop("ADDONS_CHECKOUT", None)
            else:
                os.environ["ADDONS_CHECKOUT"] = value
            body = self.get("/more.html")[1]
            for k in products.ADDON_PAY_KEYS:
                self.assertNotIn(products.PAY_LINKS[k], body, value)
                self.assertNotIn(k, body, value)
            self.assertIn('data-pay="payLinkCheck"', body)

    def test_page_view_line_is_printed_for_the_new_pages(self):
        # The handler prints the PV line after it writes the response, on the server thread, so the client can
        # return first. Keep stdout captured until the line shows up (bounded wait) instead of reading it at once.
        import io, contextlib, time
        for page in ("/more.html", "/faq.html"):
            buf = io.StringIO()
            want = re.compile(r"PV \d{4}-\d\d-\d\dT[\d:]+Z %s ref=-" % re.escape(page))
            with contextlib.redirect_stdout(buf):
                self.get(page)
                deadline = time.monotonic() + 5
                while not want.search(buf.getvalue()) and time.monotonic() < deadline:
                    time.sleep(0.01)
            self.assertRegex(buf.getvalue(), want)

    def test_delivery_wording_one_number(self):
        for page in ("/", "/more.html", "/faq.html", "/for/dentists", "/thanks.html"):
            text = re.sub(r"<[^>]+>", " ", self.get(page)[1])
            for sentence in re.findall(r"[^.]*business days[^.]*\.", text):
                self.assertRegex(sentence, r"\b[235] business days", sentence)
        self.assertIn("within 2 business days after payment and completed intake", self.get("/for/dentists")[1])
        self.assertIn("within 2 business days after payment and completed intake", self.get("/thanks.html")[1])


class PreviewMode(PageBase):
    PAGES = ("/", "/more.html", "/faq.html", "/for/dentists", "/privacy.html", "/refunds.html", "/thanks.html")

    def test_off_by_default_and_for_any_value_but_1(self):
        for value in (None, "", "0", "true", "on", "11", " 1"):
            if value is None:
                os.environ.pop("AIVIS_PREVIEW", None)
            else:
                os.environ["AIVIS_PREVIEW"] = value
            for page in self.PAGES:
                body = self.get(page)[1]
                self.assertNotIn("preview-strip", body, (value, page))
                self.assertNotIn("PREVIEW", body, (value, page))
                self.assertNotIn("noindex, nofollow", body, (value, page))
            self.assertIn("Allow: /", self.get("/robots.txt")[1])

    def test_on_adds_strip_and_noindex_and_robots_disallow_all(self):
        os.environ["AIVIS_PREVIEW"] = "1"
        for page in self.PAGES:
            body = self.get(page)[1]
            self.assertEqual(body.count('<div class="preview-strip"'), 1, page)
            self.assertIn("PREVIEW — not the live site. Checkout buttons are real: do not pay.", body, page)
            self.assertIn('<meta name="robots" content="noindex, nofollow">', body, page)
            self.assertRegex(body, r"<body[^>]*><div class=\"preview-strip\"", page)      # first thing in the page
        self.assertEqual(self.get("/robots.txt")[1], "User-agent: *\nDisallow: /\n")
        self.assertNotIn("preview-strip", self.get("/assets/style.css")[1].replace(".preview-strip{", ""))

    def test_strip_css_is_at_most_32px_and_not_sticky(self):
        css = open(os.path.join(SITE, "assets", "style.css"), encoding="utf-8").read()
        rule = re.search(r"\.preview-strip\{([^}]*)\}", css).group(1)
        self.assertIn("max-height:32px", rule)
        self.assertNotRegex(rule, r"position:\s*(sticky|fixed)")


class Untouched(unittest.TestCase):
    def test_refunds_html_is_byte_for_byte_unchanged(self):
        with open(os.path.join(SITE, "refunds.html"), "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), REFUNDS_SHA256)

    def test_5_business_days_only_as_the_refund_rule(self):
        for page in ("index.html", "more.html", "faq.html", "thanks.html"):
            for s in re.findall(r"[^.]*5 business days[^.]*\.", open(os.path.join(SITE, page), encoding="utf-8").read()):
                self.assertRegex(s, r"(?i)refund", page)
        for q, a in discovery.FAQ:
            if "5 business days" in a:
                self.assertIn("refund", a.lower())

    def test_home_faq_is_six_of_the_full_list(self):
        self.assertEqual(len(discovery.HOME_FAQ), 6)
        self.assertEqual(len(set(discovery.HOME_FAQ)), 6)


if __name__ == "__main__":
    unittest.main()
