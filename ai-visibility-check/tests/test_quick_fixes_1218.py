"""CR-avc-homepage-sample-quick-fixes-2026-12-18, site side: the home page without the tall picture, "What arrives & when"
next to the $149 button, the sample in the third person, the FAQ length claim, the sample polish. Static files and the
loopback server only; no network, no AI call."""
import json, os, re, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "site"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "engine"))
from test_home_redesign import PageBase  # noqa: E402
import discovery  # noqa: E402
from aivis import report_parts as rp  # noqa: E402

SITE = os.path.join(os.path.dirname(HERE), "site")
FIX = os.path.join(os.path.dirname(HERE), "engine", "tests", "fixtures")
with open(os.path.join(FIX, "sample-pins.json"), encoding="utf-8") as _f:
    PINS = json.load(_f)
SECOND = re.compile(r"\b(?:you|your|yours|yourself)\b", re.I)


def read(name):
    with open(os.path.join(SITE, name), encoding="utf-8") as f:
        return f.read()


def flat(text):
    return re.sub(r"\s+", " ", text).strip()


def sample_html_text():
    import html
    s = re.sub(r"<style>.*?</style>|<script.*?</script>", " ", read("sample-report.html"), flags=re.S)
    return flat(html.unescape(re.sub(r"<[^>]+>", " ", s)))


def sample_pdf_pages():
    from pypdf import PdfReader
    return [p.extract_text() for p in PdfReader(os.path.join(SITE, "sample-report.pdf")).pages]


def questions():
    with open(os.path.join(FIX, "sample-2026-12-18", "answers.json"), encoding="utf-8") as f:
        return sorted({a["prompt"] for a in json.load(f)}, key=len, reverse=True)


def outside_quotes(text, pdf=False):
    """The text a reader takes as the report's own words: quoted AI answers and the customer questions (quoted as asked,
    "who do you recommend") are taken out first."""
    for q in questions():
        q = q.replace("\u2013", "-").replace("\u2019", "'") if pdf else q
        text = text.replace(q, " ")
    return re.sub(r'"[^"]*"' if pdf else r"\u201c[^\u201d]*\u201d", " ", text)


class Home(PageBase):
    def setUp(self):
        super().setUp()
        self.body = self.get("/")[1]

    def test_1_no_full_page_picture_and_the_caption_and_link_stay(self):
        self.assertNotIn("sample-report.png", self.body)
        self.assertNotIn("sample-report.png", read("index.html"))
        sec = self.body.split('<section id="sample">', 1)[1].split("</section>", 1)[0]
        self.assertNotIn("<img", sec)
        self.assertIn("Real sample report (run of 18 Dec 2026, on paid-report settings)", sec)
        self.assertIn('<a href="sample-report.html" target="_blank">See the sample report</a>', sec)
        self.assertFalse(os.path.exists(os.path.join(SITE, "assets", "sample-report.png")))   # nothing refers to it now
        css = read(os.path.join("assets", "style.css"))
        self.assertNotIn(".sample img", css)

    def test_2_what_arrives_and_when_sits_next_to_the_149_button(self):
        buy = self.body.split('<section id="buy">', 1)[1].split("</section>", 1)[0]
        card = buy.split('<div class="pricecard">', 1)[1]
        block = card.split('<div class="arrives">', 1)[1].split("</div>", 1)[0]
        self.assertIn("<b>What arrives &amp; when</b>", block)
        for item in ("private web page (HTML)", "PDF", "prioritized fix list"):
            self.assertIn(item, block)
        self.assertLess(card.index('class="arrives"'), card.index('data-pay="payLinkCheck"'))   # above the $149 button
        # the delivery promise is thanks.html's, word for word
        self.assertIn(discovery.DELIVERY_TIMING, read("thanks.html"))
        self.assertIn(f"Delivered {discovery.DELIVERY_TIMING}.", block)
        self.assertEqual(buy.count(discovery.DELIVERY_TIMING), 1)
        for keep in ("<b>$149</b> one-time", "Get the full report \u2014 $149", "Refund policy", "No ranking guarantees."):
            self.assertIn(keep, buy)
        # checkout guardrail (INC-2026-12-13-01): data-pay stays directly before href; the served /go/ form and "no raw
        # Polar link" are checked with AVC_TRACK=1 in test_predeploy_go.CheckoutGuardrail
        self.assertRegex(buy, r'<a class="btn" data-pay="payLinkCheck" href="[^"]+">Get the full report')

    def test_hero_preview_has_the_score_line(self):
        hero = self.body.split('<section class="hero">', 1)[1].split("</section>", 1)[0]
        self.assertIn(f"<p class='small'>{rp.SAMPLE_SCORE_LINE}</p>", hero)
        self.assertIn("named this practice in 0 of the 72 answers", hero)


class SampleThirdPerson(unittest.TestCase):
    def test_4_no_second_person_outside_quotes_html_and_pdf(self):
        html_left = SECOND.findall(outside_quotes(sample_html_text()))
        self.assertEqual(html_left, [])
        pdf_left = SECOND.findall(outside_quotes(flat(" ".join(sample_pdf_pages())), pdf=True))
        self.assertEqual(pdf_left, [])

    def test_the_check_itself_finds_second_person(self):
        self.assertTrue(SECOND.findall(outside_quotes("AI named other businesses instead of you.")))
        self.assertFalse(SECOND.findall(outside_quotes("Asked \u201cWho do you recommend?\u201d")))

    def test_quoted_questions_stay_as_asked(self):
        text = sample_html_text()
        self.assertIn("Need help with dental anxiety in Raleigh, NC - who do you recommend?", text)

    def test_4_verdict_score_and_framing_line(self):
        pdf = flat(" ".join(sample_pdf_pages()))
        for page in (sample_html_text(), pdf):
            self.assertNotIn("named A general dental practice", page)
            self.assertIn("Rarely named: AI assistants named this practice in 0 of the 72 answers we counted.", page)
            self.assertIn(f"{PINS['score']} out of 100" if page is not pdf else f"{PINS['score']} / 100", page)
            self.assertIn(rp.SAMPLE_SCORE_LINE, page)
            self.assertIn(rp.third_person(rp.NO_PROOF), page)       # the no-guarantee sentence stays, about the practice
        self.assertEqual(PINS["score"], 0)


class FaqLength(unittest.TestCase):
    def test_6_faq_page_claim_matches_the_sample_pdf(self):
        answers = " ".join(a for _, a in discovery.FAQ)
        self.assertNotIn("2 to 4 pages", answers)
        n = len(sample_pdf_pages())
        for m in re.finditer(r"(\d+)(?: to (\d+))? pages", answers + " " + read("faq.html") + " " + read("index.html")):
            lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
            self.assertTrue(lo <= n <= hi, m.group(0))


class SamplePolish(unittest.TestCase):
    def test_7_no_question_phrase_in_any_name_list(self):
        html, pdf = read("sample-report.html"), flat(" ".join(sample_pdf_pages()))
        self.assertNotIn("Dental Anxiety", html)
        self.assertNotIn("Dental Anxiety", pdf)
        self.assertNotIn("Dental Anxiety", read("index.html"))
        chips = re.findall(r"<span class='chip'>([^<]+)</span>", html)
        pills = re.findall(r"<span class='pill'>([^<]+)</span>", html)
        self.assertTrue(chips and pills)
        self.assertTrue(all(re.fullmatch(r"Practice [A-Z]{1,2}", n) for n in chips + pills), set(chips + pills))

    def test_7_counts_agree_after_the_drop(self):
        oth, reg = PINS["other_businesses"], PINS["register"]
        self.assertEqual(oth, 160)                     # 161 before: "Dental Anxiety" was counted as a business
        self.assertEqual((reg["confirmed"], reg["named"]), (92, 160))
        html, pdf = sample_html_text(), flat(" ".join(sample_pdf_pages()))
        for page in (html, pdf):
            self.assertIn(f"{oth} other businesses", page)
            self.assertIn(f"{reg['named'] - reg['confirmed']} of the {reg['named']} other practices", page)
            self.assertNotIn("161", page)

    def test_7_no_fragment_quote(self):
        html, pdf = sample_html_text(), flat(" ".join(sample_pdf_pages()))
        for page in (html, pdf):
            self.assertNotIn("DDS (4.9 from 17 reviews)", page)
            self.assertNotRegex(page, r"[\u201c\"]DDS\b")
            self.assertIn("no reason was given in the answers", page)

    def test_7_one_line_above_the_question_cards(self):
        html, pdf = sample_html_text(), flat(" ".join(sample_pdf_pages()))
        line = f"This practice appears for none of the {PINS['questions']} questions."
        for page in (html, pdf):
            self.assertIn(line, page)
            self.assertNotIn("never appear for", page.lower())

    def test_8_still_no_empty_answer(self):
        self.assertEqual(PINS["answers_blank"], 0)
        self.assertNotIn("came back empty and were not counted", sample_html_text())


if __name__ == "__main__":
    unittest.main()
