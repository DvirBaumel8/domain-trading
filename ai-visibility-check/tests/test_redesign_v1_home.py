"""CR-avc-redesign-analytics-v1-2026-12-18 A1 (acceptance 1, 2 and 8 on the home page): the hero's sample preview,
the CTAs, one Buy button, the trust row and the claims lint, on the HTML the server really serves. Loopback only."""
import os, re, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "site"))
from test_home_redesign import PageBase
import discovery

SITE = os.path.join(os.path.dirname(HERE), "site")
ENGINE_TESTS = os.path.join(os.path.dirname(HERE), "engine", "tests")


def flat(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).replace("&#x27;", "'").replace("&amp;", "&")


class Hero(PageBase):
    def setUp(self):
        super().setUp()
        self.body = self.get("/")[1]
        self.hero = self.body.split('<section class="hero">', 1)[1].split("</section>", 1)[0]

    def test_preview_is_labelled_and_names_only_practice_aliases(self):
        mini = self.hero.split("<div class='mini'", 1)[1]
        self.assertIn("<p class='mini-label'>Sample report (example)</p>", mini)
        self.assertIn("aria-label='Sample report (example)'", mini)
        pills = re.findall(r"<span class='pill'>([^<]+)</span>", mini)
        self.assertTrue(pills)
        self.assertTrue(all(re.fullmatch(r"Practice [A-Z]{1,2}", p) for p in pills), pills)
        self.assertNotIn("<img", self.hero)                         # no logo, rating, avatar or picture (M5, M6)
        self.assertNotRegex(self.hero, r"[★☆]|\d(\.\d)? stars|reviews")

    def test_preview_carries_the_sample_facts_in_body_text(self):
        facts = flat(self.hero.split("<div class='mini-facts'>", 1)[1].split("</div>", 1)[0])
        for fact in ("This is a sample", "picked before the run by a fixed rule", "real run of 18 Dec 2026",
                     "today's paid reports also ask all 3 with web search", "its numbers will differ"):
            self.assertIn(fact, facts)
        self.assertNotIn("came back empty", facts)      # the 18 Dec run had 0 empty answers: no empty-count line (CR A4)
        self.assertNotIn("<details", self.hero)
        css = open(os.path.join(SITE, "assets", "style.css"), encoding="utf-8").read()
        self.assertNotRegex(css, r"\.mini-facts[^{]*\{[^}]*font-size")
        self.assertNotRegex(css, r"\.mini-facts[^{]*\{[^}]*color")

    def test_ctas_free_check_first_sample_second_and_no_buy_in_the_hero(self):
        self.assertIn('<p class="cta"><a class="btn" href="#check">Try the free quick check</a> '
                      '<a class="seelink" href="sample-report.html">See a sample report</a></p>', self.hero)
        self.assertNotIn("data-pay", self.hero)
        self.assertNotIn("pricecard", self.hero)

    def test_one_buy_block_lower_down_and_the_nav_button_is_desktop_only(self):
        self.assertEqual(self.body.count('<div class="pricecard">'), 1)
        buy = self.body.split('<section id="buy">', 1)[1].split("</section>", 1)[0]
        self.assertIn(discovery.price_card_html(), buy)
        for text in ("<b>$149</b> one-time", "Delivered within 2 business days after payment and completed intake.",
                     "Refund policy", "No ranking guarantees."):
            self.assertIn(text, buy)
        css = open(os.path.join(SITE, "assets", "style.css"), encoding="utf-8").read()
        self.assertIn("@media(max-width:640px){nav .navr>a.btn{display:none}", css)
        nav = self.body.split("<nav>", 1)[1].split("</nav>", 1)[0]
        self.assertEqual(len(re.findall(r'class="btn" data-pay="payLinkCheck"', nav)), 1)

    def test_trust_row_is_honest_items_only(self):
        trust = self.body.split('<ul class="trust">', 1)[1].split("</ul>", 1)[0]
        items = re.findall(r"<li>(.*?)</li>", trust, re.S)
        self.assertEqual(len(items), 4)
        self.assertIn('<a href="sample-report.html">web report</a> · <a href="sample-report.pdf">PDF</a>', items[0])
        self.assertIn("for other trades names are not register-checked", items[1])
        self.assertIn('href="refunds.html"', items[2])
        self.assertNotIn("money-back", trust.lower())
        self.assertEqual(items[3], "Not affiliated with OpenAI, Google or Anthropic.")


class ClaimsLintHome(PageBase):                 # acceptance 8 (M13), home page side
    def test_home_has_no_banned_claims(self):
        text = flat(self.get("/")[1].split("<main>", 1)[1].split('<section id="faq">', 1)[0])
        text = text.replace("No ranking guarantees", "")
        for rx in (r"guarantee", r"money-back", r"#1\b", r"\bboost", r"trusted by", r"\brated\b", r"\breviews?\b",
                   r"[★☆]", r"\bimpact\b"):
            self.assertNotRegex(text, re.compile(rx, re.I))


if __name__ == "__main__":
    unittest.main()
