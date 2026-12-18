"""CR-avc-redesign-analytics-v1-2026-12-18 A2 and A3 (acceptance 2-8): the card layout of the HTML report and the PDF.
$0, offline: the stored Raleigh fixture and small saved-answer fixtures only."""
import io, os, re, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

from pypdf import PdfReader

from aivis import report_parts as rp
from aivis import report_pdf
from aivis.report_pro import CSS, UNBRANDED_NAME, render, sample_notice
from test_round1_quality import DATE, saved, small_result
from test_sample_fixes import LABEL, result

NOTE = "Real run on 4 Dec 2026 for a test practice."
PARTIAL = "Only 1 of 3 assistants answered, so this report is partial."
LOGO = "data:image/png;base64,iVBORw0KGgo="


def text_of(pdf):
    return re.sub(r"\s+", " ", " ".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages))


def flat(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).replace("&#x27;", "'").replace("&amp;", "&")


def zero_blank():
    return small_result([saved("claude", "1. Home Dental Co\n2. Alpha Smiles", "q1"),
                         saved("claude", "1. Alpha Smiles\n2. Beta Dental Care", "q2")],
                        roster=("Home Dental Co", "Alpha Smiles"))


def lint(text):
    """The claims-lint matches in a page's text, the words the CR bans; quotes from AI answers are left out (they are
    what the AI said, never our claim)."""
    text = re.sub(r"“[^”]*”|\"[^\"]*\"", "", text)
    text = text.replace("No ranking guarantees", "").replace("not guarantees", "")     # the two denials we print
    return [m.group(0) for m in re.finditer(r"guarantee|money-back|#1\b|\bboost|trusted by|[★☆]|\bimpact\b", text, re.I)]


class Disclosures(unittest.TestCase):           # acceptance 2 (M3)
    def setUp(self):
        self.page = render(result(), sample=True, anonymize=True, target_label=LABEL, run_note=NOTE, date=DATE)

    def test_sample_facts_sit_right_after_the_summary_card_outside_any_details(self):
        after = self.page.split("<div class='summary'>", 1)[1]
        card_end = after.index("<div class='disclose'>")
        self.assertNotIn("<h2>", after[:card_end])                 # nothing but the card comes before the facts
        box = after[card_end:].split("</div>", 1)[0]
        for fact in ("This is a sample report.", NOTE, "its numbers will differ"):
            self.assertIn(fact, flat(box))
        self.assertNotIn("<details", self.page.split("<h2>", 1)[0])
        self.assertIn("2 answers came back empty and were not counted", flat(self.page.split("<h2>", 1)[0]))

    def test_disclosure_text_is_body_size_and_body_colour(self):
        rule = re.search(r"\.disclose\{([^}]*)\}", CSS).group(1)
        self.assertNotIn("font-size", rule)                        # inherits the body size (15px)
        self.assertIn("color:#111827", rule)
        self.assertNotRegex(CSS, r"\.disclose p\{[^}]*font-size")
        self.assertNotIn("#fffbeb", CSS)                           # no yellow alert box anywhere
        self.assertNotIn("#fcd34d", CSS)

    def test_pdf_carries_the_same_facts_under_the_summary(self):
        text = text_of(report_pdf.build(result(), DATE, "AI Visibility Check", anonymize=True, target_label=LABEL, run_note=NOTE))
        i = text.index("This is a sample report.")
        self.assertLess(text.index("AI visibility"), i)
        self.assertLess(i, text.index("By AI assistant"))
        self.assertIn(re.sub(r"\s+", " ", sample_notice(NOTE, True)), text)
        self.assertIn("2 answers came back empty and were not counted", text[:i])


class Partial(unittest.TestCase):                # acceptance 3 (M4)
    def test_partial_notice_is_first_in_html_and_pdf(self):
        page = render(result(), partial_note=PARTIAL, date=DATE)
        top = page.split("<div class='summary'>", 1)[0]
        self.assertIn(f"<div class='notice'><b>{PARTIAL}</b> Do not rely on these numbers.</div>", top)
        text = text_of(report_pdf.build(result(), DATE, "B", partial_note=PARTIAL))
        self.assertLess(text.index("Do not rely on these numbers."), text.index("/ 100"))


class EmptyAnswers(unittest.TestCase):          # acceptance 4 (M1)
    def test_stored_sample_shows_two_grey_no_answer_badges_and_the_count(self):
        page = render(result(), sample=True, anonymize=True, target_label=LABEL, run_note=NOTE, date=DATE)
        self.assertEqual(page.count("<span class='st na'>No answer</span>"), 2)
        self.assertIn("<p class='counted'>13 of 15 answers counted. 2 answers came back empty and were not counted.", page)

    def test_zero_blank_report_has_no_empty_count_note(self):
        res = zero_blank()
        self.assertEqual(res.score.blank_answers, 0)
        page = render(res, date=DATE)
        self.assertNotIn("answers counted.", page)
        self.assertNotIn("came back empty", page)
        self.assertNotIn("No answer", page)
        self.assertNotIn("came back empty", text_of(report_pdf.build(res, DATE, "B")))


class Layout(unittest.TestCase):                # acceptance 5 (M7, M9)
    def setUp(self):
        self.page = render(result(), sample=True, anonymize=True, target_label=LABEL, run_note=NOTE, date=DATE)

    def test_question_cards_on_a_phone_and_a_fixed_table_on_a_desktop(self):
        media = CSS.split("@media(max-width:640px){", 1)[1].split("@page", 1)[0]
        self.assertIn("table.qt tr{border:1px solid", media)
        self.assertIn('table.qt td.eng:before{content:attr(data-label) ": "', media)
        self.assertIn("table.qt{table-layout:fixed}", CSS)
        for word in ("Named", "Not named", "No answer"):
            self.assertIn(f">{word}</span>", self.page)
        self.assertIn("<span class='inst-l'>AI named instead: </span><span class='pill'>Practice ", self.page)
        self.assertNotIn("anywhere", CSS)

    def test_recommendation_cards_have_grade_and_effort_and_no_impact(self):
        recs = self.page.split("<ol class='recs'>", 1)[1].split("</ol>", 1)[0]
        cards = re.findall(r"<li class='rec'>.*?</li>", recs)
        self.assertEqual(len(cards), len(result().findings))
        for c in cards:
            self.assertIn("effort: ", c)
            self.assertRegex(c, r"<span class='tag( e)?'>[^<]+</span><span class='tag'>effort")
        self.assertNotRegex(self.page.lower(), r"impact")
        self.assertIn(rp.third_person(rp.NO_PROOF), self.page)       # the sample: "whether AI names this practice"

    def test_could_not_confirm_keeps_the_explanation_outside_details_and_prints_the_list(self):
        sec = self.page.split("Could not confirm; check these by hand</h2>", 1)[1]      # the sample's third person
        before, inside = sec.split("<details class='cc'>", 1)
        self.assertIn("may well be real businesses", before)
        self.assertRegex(inside, r"^<summary>Show all 44 names</summary>")
        self.assertEqual(inside.split("</details>", 1)[0].count("<span class='chip'>"), 44)
        self.assertEqual(inside.split("<p class='print-list'>", 1)[1].split("</p>", 1)[0].count("Practice "), 44)
        self.assertIn("details.cc{display:none}.print-list{display:block}", CSS.split("@media print", 1)[1])


class Agency(unittest.TestCase):                # acceptance 6
    def test_branded_and_unbranded_use_the_card_layout_and_keep_their_options(self):
        branded = render(result(), date=DATE, brand="Northwind Digital", accent="#1D4ED8", logo=LOGO, hide_vendor=True,
                         prepared_for="Client Co", contact_line="Call us")
        plain = render(result(), date=DATE, brand=UNBRANDED_NAME, hide_vendor=True)
        for page in (branded, plain):
            self.assertIn("<div class='summary'>", page)
            self.assertIn("<ol class='recs'>", page)
            self.assertIn("13 of 15 answers counted", page)
            self.assertNotIn("AI VISIBILITY CHECK", page)
        self.assertIn(f"<img src='{LOGO}'", branded)
        self.assertIn(".brand{color:#1D4ED8}", branded)
        self.assertIn("Prepared for Client Co", branded)
        self.assertIn("Call us", branded)
        pdf = text_of(report_pdf.build(result(), DATE, "Northwind Digital", accent="#1D4ED8", prepared_for="Client Co"))
        self.assertIn("Prepared for Client Co", pdf)
        self.assertIn("Evidence: ", pdf)


class PdfParity(unittest.TestCase):             # acceptance 7 (M8): every headline number, notice and disclosure
    CASES = {
        "sample": dict(anonymize=True, target_label=LABEL, run_note=NOTE),
        "paid": {},
        "partial": dict(partial_note=PARTIAL),
        "agency": dict(brand="Northwind Digital", accent="#1D4ED8", prepared_for="Client Co"),
    }

    def test_headline_numbers_notices_and_disclosures_match(self):
        res = result()
        s = res.score
        hits = sum(p.target_hits for p in s.providers)
        for name, kw in self.CASES.items():
            brand = kw.pop("brand", "AI Visibility Check")
            html_kw = dict(kw, sample=bool(kw.get("run_note")))
            page = flat(render(res, date=DATE, brand=brand, **html_kw))
            text = text_of(report_pdf.build(res, DATE, brand, **html_kw))
            kw["brand"] = brand if name == "agency" else kw.get("brand")
            # the public sample's verdict says "this practice" (CR quick fixes 18 Dec, item 4); the others name the business
            label = rp.SAMPLE_SUBJECT if html_kw["sample"] else (kw.get("target_label") or res.target)
            wanted = [f"{s.score}", f"{hits}/{s.total_answers}", "4 of 48", "48", rp.counted_line(s),
                      rp.blank_sentence(s.blank_answers), rp.verdict(res, label)]
            wanted += [f"{p.target_hits}/{p.answers} ({p.rate:.0%})" for p in s.providers]
            if "partial_note" in kw:
                wanted += [PARTIAL, "Do not rely on these numbers."]
            if kw.get("run_note"):
                wanted += ["This is a sample report.", re.sub(r"\s+", " ", sample_notice(NOTE, True)), rp.SAMPLE_SCORE_LINE]
            for w in wanted:
                self.assertIn(w, page, (name, w))
                self.assertIn(w, text, (name, w))

    def test_sample_pdf_is_deterministic_and_latin1_text_badges(self):
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))
        import golden
        undo = golden._fixed_pdf_date()
        try:
            a = report_pdf.build(result(), DATE, "B", anonymize=True, target_label=LABEL, run_note=NOTE)
            b = report_pdf.build(result(), DATE, "B", anonymize=True, target_label=LABEL, run_note=NOTE)
        finally:
            undo()
        self.assertEqual(a, b)
        text = text_of(a)
        self.assertIn("No answer", text)
        self.assertNotRegex(text, "[✓✗]")


class ClaimsLint(unittest.TestCase):            # acceptance 8 (M13), report side (the home page side: tests/test_redesign_v1_home.py)
    def test_sample_html_and_pdf_have_no_banned_claims(self):
        page = render(result(), sample=True, anonymize=True, target_label=LABEL, run_note=NOTE, date=DATE)
        quotes_out = page.split("<h2>Why AI picked the top names</h2>", 1)
        body = quotes_out[0] + (quotes_out[1].split("</ul>", 1)[1] if len(quotes_out) > 1 else "")
        self.assertEqual(lint(flat(body)), [])
        text = text_of(report_pdf.build(result(), DATE, "B", anonymize=True, target_label=LABEL, run_note=NOTE))
        a, b = text.split("Why AI picked the top names", 1)
        self.assertEqual(lint(a + b.split("Example answer", 1)[1]), [])

    def test_the_lint_catches_each_banned_word(self):
        for bad in ("A money-back promise", "We guarantee results", "#1 in town", "boost your rank", "Trusted by 500",
                    "★★★★★", "impact: high"):
            self.assertTrue(lint(bad), bad)
        self.assertEqual(lint("No ranking guarantees."), [])


if __name__ == "__main__":
    unittest.main()
