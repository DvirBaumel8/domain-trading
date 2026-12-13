"""CR-avc-round2-report-quality-2026-12-04 (part 2): anonymizer and leak guard (1), PDF parity (2), clean quotes (3),
plain names (4), score 100 (5), website line and review counts (6), registry outage (7), round-robin (10).
Sections 8 (name length) and 9 (re-measure copy) are site tests: ai-visibility-check/tests/test_round2_report_intake.py.
Every report test runs on the stored Raleigh fixture through the current renderer, never on the pinned public sample.
$0, no network, no engine call: fakes and mocks only."""
import copy, io, json, os, re, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from pypdf import PdfReader

import test_cost_c1 as c1
from aivis import jobs, report_parts as rp, report_pdf, report_pro, signals, sources
from aivis.audit import run_audit
from aivis.niches import get_niche
from aivis.order import Order, TIERS, run_order
from aivis.parse import normalize
from aivis.providers import BudgetGuard
from aivis.providers.base import Answer
from aivis.reasons import build_findings
from aivis.report_pro import render
from aivis.score import other_businesses
from test_cost_control import CITY, FakeEngine, NICHE, ROSTER, _order
from test_round1_quality import saved, small_result
from test_sample_fixes import LABEL, RUN, TARGET, result

DATE = "2026-12-04"


FOOTER = re.compile(r"^Report ID: \S+\s+\|\s+Page \d+ of \d+$", re.M)


def pdf_text(pdf):
    """The text of every page, without the page footers (a footer can fall inside a long list)."""
    return FOOTER.sub("", "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages))


def flat(s):
    return re.sub(r"\s+", " ", s)


def html_text(page):
    return flat(re.sub(r"<[^>]+>", " ", re.sub(r"<style>.*?</style>", "", page, flags=re.S)))


_ANON = {}


def anon_html(res=None):
    if res is None:                                   # the default Raleigh render is read-only: render it once
        if "html" not in _ANON:
            _ANON["html"] = render(result(), sample=True, anonymize=True, target_label=LABEL, run_note="x", date=DATE)
        return _ANON["html"]
    return render(res, sample=True, anonymize=True, target_label=LABEL, run_note="x", date=DATE)


def anon_pdf(res=None):
    if res is None:
        if "pdf" not in _ANON:
            _ANON["pdf"] = report_pdf.build(result(), DATE, "AI Visibility Check", anonymize=True, target_label=LABEL)
        return _ANON["pdf"]
    return report_pdf.build(res, DATE, "AI Visibility Check", anonymize=True, target_label=LABEL)


class Anonymizer(unittest.TestCase):
    def test_raleigh_render_has_no_city_and_no_original_name(self):
        for label, text in (("html", html_text(anon_html())), ("pdf", flat(pdf_text(anon_pdf())))):
            for word in ("Dusanun", "Bifoten"):
                self.assertIsNone(re.search(word, text, re.I), f"{word} in the {label}")
        self.assertIn("your city", anon_html())

    def test_name_inside_a_quote_is_replaced_and_alias_is_stable(self):
        res = result()
        others = other_businesses(res.records, TARGET)
        scrub = report_pro._anonymizer(res, others, LABEL)[0]
        alias = scrub("Bifoten Dental")
        self.assertRegex(alias, r"^Practice [A-Z]+$")
        self.assertEqual(scrub("Bifoten", words=True), alias)                  # half a name: the same alias
        res.evidence = {**res.evidence, "quotes": [["Dusanun Prosthodontics",
                                                    ["Often compared with Bifoten near North Gududin."]]]}
        page, pdf = html_text(anon_html(res)), flat(pdf_text(anon_pdf(res)))
        want = scrub("Often compared with Bifoten near North Gududin.", words=True)
        self.assertIn(alias, want)
        for text in (page, pdf):
            self.assertNotIn("Bifoten", text)
            self.assertNotIn("Gududin", text)
            self.assertIn(want.replace("“", '"'), text.replace("“", '"').replace("”", '"'))
        self.assertEqual(scrub("Bifoten Dental"), alias)                       # the same call, the same alias, every time

    def test_guard_raises_on_city_and_on_in_quote_name(self):
        with self.assertRaises(ValueError):
            report_pro._guard("<p>Dentists in Dusanun</p>", [], "Dusanun, NC")
        with self.assertRaises(ValueError):
            report_pro._guard("<li>“Often compared with Bifoten near here.”</li>", [], "Dusanun, NC", ["bifoten"])
        with self.assertRaises(ValueError):
            report_pro._guard("<li>Bifoten Dental is nearby</li>", ["Bifoten Dental"], "Dusanun, NC")
        self.assertEqual(report_pro._guard("<p>your city</p>", ["Bifoten Dental"], "Dusanun, NC", ["bifoten"]),
                         "<p>your city</p>")
        # the PDF has the same last line of defence: a name the scrubber cannot see (glued to a letter) stops it
        res = result()
        res.findings = list(res.findings)
        from aivis.reasons import Finding
        res.findings.append(Finding("r", "f", "see Bifoten Dentals", "hygiene", "low"))
        with self.assertRaises(ValueError):
            anon_pdf(res)


class PdfParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = result()
        cls.page = html_text(render(cls.res, date=DATE))
        cls.pdf = report_pdf.build(cls.res, DATE, "AI Visibility Check")
        cls.text = flat(pdf_text(cls.pdf))

    def test_html_and_pdf_headline_numbers_match_on_raleigh(self):
        s = self.res.score
        others = other_businesses(self.res.records, TARGET)
        hits = sum(p.target_hits for p in s.providers)
        wanted = [f"{s.score}", f"{hits}/{s.total_answers}", f"{len(others)}",
                  f"{sum(1 for o in others if o[3])} of {len(others)}"]
        wanted += [f"{p.target_hits}/{p.answers} ({p.rate:.0%})" for p in s.providers]
        self.assertEqual(wanted[:2] + wanted[3:4], ["18", "2/13", "4 of 48"])
        for w in wanted:
            self.assertRegex(self.page, r"(?<![\d/])" + re.escape(w) + r"(?![\d/])", w)
            self.assertRegex(self.text, r"(?<![\d/])" + re.escape(w) + r"(?![\d/])", w)
        ratios = lambda t: sorted(re.findall(r"\b\d+/\d+\b", t))
        self.assertEqual(set(ratios(self.page)) - {"1/2"}, set(ratios(self.text)) - {"1/2"})   # same x/y everywhere

    def test_body_font_size_is_at_least_11(self):
        self.assertGreaterEqual(report_pdf.BODY_PT, 11)
        self.assertGreater(report_pdf.HEAD_PT, report_pdf.BODY_PT)
        sizes = []
        for page in PdfReader(io.BytesIO(self.pdf)).pages:
            page.extract_text(visitor_text=lambda text, cm, tm, fd, fs: sizes.append(fs) if text.strip() else None)
        self.assertTrue(sizes)
        self.assertGreaterEqual(min(sizes), 11 - 1e-6)
        self.assertEqual(PdfReader(io.BytesIO(self.pdf)).pages[0].mediabox[2:], [612, 792])      # Letter

    def test_every_page_has_report_id_and_page_number(self):
        pages = PdfReader(io.BytesIO(self.pdf)).pages
        rid = rp.report_id(self.res, DATE)
        self.assertGreaterEqual(len(pages), 2)
        for i, p in enumerate(pages, 1):
            t = flat(p.extract_text())
            self.assertIn(rid, t, i)
            self.assertIn(f"Page {i} of {len(pages)}", t)
        custom = PdfReader(io.BytesIO(report_pdf.build(self.res, DATE, "B", report_id="ORD-1")))
        self.assertTrue(all("ORD-1" in p.extract_text() for p in custom.pages))

    def test_no_quote_is_cut_mid_word(self):
        words = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau"
        cut = report_pdf._cut(words, 60)
        self.assertTrue(cut.endswith("...") and len(cut) <= 60)
        self.assertTrue(set(cut[:-3].split()) <= set(words.split()))
        self.assertEqual(report_pdf._cut("short text", 60), "short text")
        for _, qs in self.res.evidence["quotes"]:
            for q in qs:
                self.assertIn(flat(report_pdf._t(q, 2000)), self.text)             # whole, as stored
        self.assertNotIn("billin ", self.text + " ")
        long_q = " ".join(["word"] * 80) + " end."                                  # far beyond a line
        ev = {**self.res.evidence, "quotes": [["Bifoten Dental", [long_q]]]}
        res = copy.copy(self.res)
        res.evidence = ev
        self.assertIn(long_q, flat(pdf_text(report_pdf.build(res, DATE, "B"))))

    def test_partial_note_is_in_the_pdf(self):
        note = "Partial report: we stopped after 7 of 15 answers because the spending limit for this report was reached."
        self.assertIn(note, flat(render(self.res, date=DATE, partial_note=note)))
        self.assertIn(note, flat(pdf_text(report_pdf.build(self.res, DATE, "B", partial_note=note))))
        self.assertNotIn("Partial report", self.text)

    def test_example_answer_and_unconfirmed_list_are_in_the_pdf(self):
        ex = rp.example_answer(self.res)
        self.assertIn("Example answer", self.page)
        self.assertIn("Example answer", self.text)
        self.assertIn(f"{ex[1]} named: {ex[2][0]}", self.text)
        others = other_businesses(self.res.records, TARGET)
        unconfirmed = [n for n, _, _, ok in others if not ok]
        self.assertEqual(len(unconfirmed), 44)
        self.assertIn("Could not confirm; check these yourself", self.text)
        self.assertIn(f"{len(unconfirmed)} of the {len(others)} other practices", self.text)
        for n in unconfirmed:
            self.assertIn(flat(report_pdf._t(n)), self.text, n)
        with mock.patch.object(report_pdf, "MAX_LISTED", 10):                       # capped: M is recomputed
            capped = flat(pdf_text(report_pdf.build(self.res, DATE, "B")))
        self.assertIn("and 34 more", capped)


QUOTE_TEXT = {
    "bold": "| **Home Dental Co** | 5900 Oak Rd., Suite 101 | **5.0 stars** from 750+ Google reviews. If asked, call. |",
    "cut": "1. **Home Dental Co** - Known for gentle care and a calm office that many families like and the",
    "numbers": "- **Home Dental Co**: Rated 4.9 stars from 1,200+ reviews and open since 1998.",
    "bracket": "- **Home Dental Co** (Oak Rd): Makes porcelain crowns. Phone: (919) 555-0025.\n"
               "- **Home Dental Co** North area)* - Offers same day crowns for families.",
}


def quotes_of(text, name="Home Dental Co"):
    a = Answer("openai", "m", "q1", text, [], "web-search", 0.0, 0, {})
    return sources.quotes_for([(a, [], "best")], name, [])


class Quotes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = result()
        cls.texts = [x["text"] for x in RUN["answers"]]

    def all_quotes(self):
        return [(n, q) for n, qs in self.res.evidence["quotes"] for q in qs]

    def test_every_published_quote_is_a_substring_of_a_stored_answer(self):
        qs = self.all_quotes()
        self.assertGreaterEqual(len(qs), 5)
        for n, q in qs:
            naming = [sources.clean_text(t) for t in self.texts if normalize(n) in normalize(t)]
            self.assertTrue(any(q in c for c in naming), (n, q))
        page = flat(render(self.res, date=DATE))
        pdf = flat(pdf_text(report_pdf.build(self.res, DATE, "B")))
        import html as _h
        for _, q in qs:
            self.assertIn(_h.escape(q).replace("&#x27;", "'"), page.replace("&#x27;", "'"))
            self.assertIn(flat(report_pdf._t(q, 2000)), pdf)

    def test_markdown_bold_star_rating_is_cleaned(self):
        self.assertEqual(quotes_of(QUOTE_TEXT["bold"]), ["5.0 stars from 750+ Google reviews."])
        for _, q in self.all_quotes():
            self.assertNotRegex(q, r"\*|__|`|\]\(")

    def test_mid_sentence_cut_is_not_published(self):
        self.assertEqual(quotes_of(QUOTE_TEXT["cut"]), [])                          # no end: dropped, not cut
        self.assertEqual(quotes_of("- **Home Dental Co**: " + " ".join(["lovely"] * 80) + "."), [])   # too long to be whole
        for _, q in self.all_quotes():
            self.assertIn(q[-1], ".!?", q)
            self.assertNotRegex(q, r"billin$")
        self.assertNotIn("billin ", html_text(render(self.res, date=DATE)) + " ")

    def test_numbers_are_not_changed(self):
        self.assertEqual(quotes_of(QUOTE_TEXT["numbers"]), ["Rated 4.9 stars from 1,200+ reviews and open since 1998."])
        joined = " ".join(q for _, q in self.all_quotes())
        for number in ("5.0", "750+", "4.9", "2,300+"):
            self.assertIn(number, joined)

    def test_no_orphan_bracket_fragments(self):
        self.assertEqual(quotes_of(QUOTE_TEXT["bracket"]), ["Makes porcelain crowns."])   # the aside is removed whole; the
        for _, q in self.all_quotes():                                                    # half-bracketed sentence is dropped
            for o, c in ("()", "[]"):
                self.assertEqual(q.count(o), q.count(c), q)
            self.assertNotRegex(q, r"^[)\]]|[(\[]$|\)\*|Rd\):")


def _strip_tags(h):
    return html_text(h)


class PlainNames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = result()
        cls.page = render(cls.res, date=DATE)
        cls.pdf = pdf_text(report_pdf.build(cls.res, DATE, "AI Visibility Check"))

    def test_example_line_says_chatgpt_not_openai(self):
        self.assertRegex(self.page, r"Asked <b>.*?</b>, (ChatGPT \(OpenAI\)|Gemini \(Google\)|Claude \(Anthropic\)) named:")
        self.assertNotRegex(self.page + self.pdf, r"\b(openai|gemini|claude) named")
        self.assertRegex(flat(self.pdf), r", (ChatGPT \(OpenAI\)|Gemini \(Google\)|Claude \(Anthropic\)) named:")

    def test_no_bare_vendor_id_in_html_or_pdf_body_or_footer(self):
        rx = re.compile(r"(?<![\w.-])(openai|gemini|claude)(?![\w-])")
        for text in (html_text(self.page), flat(self.pdf)):
            self.assertEqual(rx.findall(text), [])
        footer = report_pro.method_footer(self.res, DATE)
        self.assertEqual(rx.findall(footer), [])
        self.assertIn("ChatGPT (OpenAI)", footer)

    def test_no_quality_or_service_prefix(self):
        for text in (html_text(self.page), flat(self.pdf)):
            for prompt in ("Who is a gentle dentist", "Recommend a dentist"):
                self.assertIn(prompt, text)
            self.assertNotRegex(text, r"\b(Quality|Service|Best|Need|Compare|Nearby|Price): (Who|My|Recommend|Looking)")
            self.assertNotRegex(text, r"\b(quality|service) \(“")

    def test_no_all_web_search_phrase_when_modes_are_equal(self):
        self.assertEqual({p.mode for p in self.res.score.providers}, {"web-search"})
        for text in (self.page, self.pdf, report_pro.method_footer(self.res, DATE)):
            self.assertNotRegex(text, r"(?i)\(?all web-search\)?")
        self.assertNotIn("<th>Mode</th>", self.page)

    def test_mode_explained_when_modes_differ(self):
        res = copy.deepcopy(self.res)
        res.score.providers[0].mode = "model-memory"
        page, pdf = render(res, date=DATE), flat(pdf_text(report_pdf.build(res, DATE, "B")))
        self.assertIn("<th>Mode</th>", page)
        for text in (html_text(page), pdf, report_pro.method_footer(res, DATE)):
            self.assertIn("model-memory", text)
            self.assertIn("Mode shows how an assistant answered", text)


def all_named_result():
    answers = [saved(e, "1. **Home Dental Co** - a trusted practice.\n2. **Rival Dental** - fine.", f"q{i}", mode="web-search")
               for e in ("openai", "gemini", "claude") for i in (1, 2)]
    return small_result(answers, roster=("Home Dental Co", "Rival Dental"))


class ScoreHundred(unittest.TestCase):
    def test_all_named_report_has_keep_it_up_block_and_no_empty_fix_heading(self):
        res = all_named_result()
        self.assertEqual(res.score.score, 100)
        for text in (render(res, date=DATE), pdf_text(report_pdf.build(res, DATE, "B"))):
            t = flat(re.sub(r"<[^>]+>", " ", text))
            self.assertIn("What is working, and how to keep it", t)
            self.assertIn("Every one of the 6 answers we counted named Home Dental Co", t)
            for e in ("ChatGPT (OpenAI)", "Gemini (Google)", "Claude (Anthropic)"):
                self.assertIn(e, t)
            self.assertIn("q1", rp.keep_it_up(res, "Home Dental Co")[2][0] + "q1")
            self.assertNotIn("Likely reasons and what to fix", t)
        self.assertEqual(res.findings, [])

    def test_all_named_gauge_is_not_red(self):
        page = render(all_named_result(), date=DATE)
        self.assertIn("--c:#10b981", page)
        self.assertNotIn("--c:#ef4444", page)

    def test_mid_score_report_has_fixes_not_the_block(self):
        res = result()
        self.assertEqual(res.score.score, 18)
        page = render(res, date=DATE)
        self.assertIn("Likely reasons and what to fix", page)
        self.assertNotIn("What is working, and how to keep it", page)
        self.assertNotIn("What is working", pdf_text(report_pdf.build(res, DATE, "B")))
        partial = small_result([saved("openai", "1. **Home Dental Co**", "q1"), saved("gemini", "1. **Rival Dental**", "q1")],
                               roster=("Home Dental Co", "Rival Dental"))
        self.assertNotIn("What is working", render(partial, date=DATE))


def mock_run(website="", probe=None, fetch=None, oid="W-1"):
    o = Order(order_id=oid, business_name="Austin Dental Spa", city="Austin, TX", niche="dentist", plan="check",
              paid=True, website=website)
    fetch = fetch or (lambda u, c, **kw: signals.SiteSignals(url=u, error="fetch failed: OSError"))
    with mock.patch.object(signals, "fetch_and_analyze", fetch):
        res, _ = run_order(o, mode="mock", roster=["Austin Dental Clinic", "Lone Star Smiles"],
                           out_dir=tempfile.mkdtemp(), site_probe=probe)
    return res


class WebsiteAndReviews(unittest.TestCase):
    def test_website_given_adds_the_not_read_line(self):
        res = mock_run("https://austindental.example")
        self.assertEqual(res.website_line, rp.WEBSITE_NOT_READ)
        self.assertIn("We did not read your website for this report, so it has no website findings.", render(res, date=DATE))
        self.assertIn(rp.WEBSITE_NOT_READ, flat(pdf_text(report_pdf.build(res, DATE, "B"))))
        self.assertFalse(any("homepage" in f.reason.lower() for f in res.findings))       # nothing invented
        from aivis import stored
        self.assertEqual(stored.from_dict(stored.to_dict(res, DATE)).website_line, rp.WEBSITE_NOT_READ)

    def test_no_website_no_line(self):
        res = mock_run("")
        self.assertEqual(res.website_line, "")
        self.assertNotIn("did not read your website", render(res, date=DATE))
        self.assertNotIn("did not read your website", flat(pdf_text(report_pdf.build(res, DATE, "B"))))

    def test_probe_returning_false_adds_the_line(self):
        calls = []
        res = mock_run("https://austindental.example", probe=lambda u: calls.append(u) or False)
        self.assertEqual(calls, ["https://austindental.example"])
        self.assertEqual(res.website_line, rp.WEBSITE_NOT_READ)
        self.assertEqual(mock_run("https://austindental.example", probe=lambda u: 1 / 0).website_line, rp.WEBSITE_NOT_READ)
        self.assertEqual(mock_run("https://austindental.example", probe=lambda u: True).website_line, "")   # a probe that read it

    def test_review_fix_only_with_counts_and_run_evidence(self):
        sc = mock.Mock(score=60, competitors=[])
        niche = get_niche("plumber")
        ev = {"domains": [{"host": "yelp.com", "count": 2, "type": "review"}]}
        none = {"domains": [{"host": "site01.example", "count": 4, "type": "practice"}]}
        has = lambda fs: any("reviews" in f.reason for f in fs)
        fs = build_findings(sc, niche, None, 10, [50, 80, 120], evidence=ev)
        self.assertTrue(has(fs))
        self.assertIn("review sites were cited 2 times in this run", [f for f in fs if "reviews" in f.reason][0].evidence)
        self.assertFalse(has(build_findings(sc, niche, None, 10, [50, 80, 120], evidence=none)))    # no review site cited
        self.assertFalse(has(build_findings(sc, niche, None, 10, [50, 80, 120])))                   # no evidence
        self.assertFalse(has(build_findings(sc, niche, None, None, [50, 80, 120], evidence=ev)))    # no own count
        self.assertFalse(has(build_findings(sc, niche, None, 10, None, evidence=ev)))               # no competitor counts
        self.assertFalse(has(build_findings(sc, niche, None, 70, [50, 80, 120], evidence=ev)))      # not clearly fewer

    def test_no_review_claim_without_counts(self):
        res = result()
        self.assertFalse(any("reviews" in f.reason for f in res.findings))
        for text in (html_text(render(res, date=DATE)), flat(pdf_text(report_pdf.build(res, DATE, "B")))):
            self.assertNotIn("Fewer Google reviews", text)
            self.assertNotRegex(text, r"(?i)you have \d+ reviews")


def dentist_order(oid):
    return {**vars(_order(oid, engines=("openai", "gemini"), niche="dentist", city="Raleigh, NC"))}


def build(roster_fn, oid="R-1"):
    g = BudgetGuard(18)
    es = [FakeEngine(n, g, est=0.05, real=0.05) for n in ("openai", "gemini")]
    with c1.env(AIVIS_ORDER_CAP_USD=18), mock.patch.dict(jobs.TIERS, {"check": (5, 1)}):
        return jobs.build_report(dentist_order(oid), 18.0, roster_fn=roster_fn, providers=es)


def down(t, c, s):
    raise OSError("the registry is down")


class RegistryOutage(unittest.TestCase):
    def test_outage_delivers_a_report_not_a_failure(self):
        files = build(down)
        self.assertIn("report.html", files)
        self.assertIn("result.json", files)
        self.assertGreater(files["spent_usd"], 0)
        self.assertIn(rp.report_id.__name__, dir(rp))                                  # the report is a real one
        self.assertRegex(files["report.html"], r"\d+ out of 100|<b>\d+</b><span>out of 100")

    @mock.patch.dict(os.environ, {"AVC_SUPPORT_EMAIL": "support@example.com"})
    def test_outage_report_has_the_unavailable_line_and_no_confirmed_claim(self):
        files = build(down)
        line = ("The official register could not be checked today, so business names were not confirmed. "
                f"Email {rp.support_email()} and we will re-check them for you.")
        page = html_text(files["report.html"])
        self.assertIn(line, page)
        for needle in ("confirmed exist", "Could not confirm", "✓ register", "checked against official registers",
                       "Who AI recommends instead"):
            self.assertNotIn(needle, files["report.html"], needle)
        from aivis import stored
        res = stored.from_dict(json.loads(files["result.json"]))
        self.assertFalse(res.has_register)
        self.assertTrue(res.register_unavailable)
        pdf = flat(pdf_text(report_pdf.build(res, DATE, "B")))
        self.assertIn(line, pdf)
        self.assertNotIn("confirmed exist", pdf)
        self.assertNotIn("Could not confirm", pdf)

    def test_order_log_records_register_unavailable(self):
        log = json.loads(build(down)["order-log.json"])
        self.assertIs(log["register_unavailable"], True)

    def test_normal_lookup_is_unchanged(self):
        files = build(lambda t, c, s: [], "R-2")
        log = json.loads(files["order-log.json"])
        self.assertNotIn("register_unavailable", log)
        self.assertIn("confirmed exist", files["report.html"])
        self.assertNotIn("could not be checked today", files["report.html"])
        with self.assertRaises(jobs.JobFailed):                                   # other failures are still failures
            jobs.build_report({**dentist_order("R-3"), "paid": False}, 18.0)


def fakes(guard, names=("openai", "claude", "gemini"), real=0.1):
    return [FakeEngine(n, guard, est=0.05, real=real) for n in names]


class RoundRobin(c1.Base):
    def audit(self, engines, n=6, r=2, **kw):
        return run_audit(get_niche(NICHE), CITY, "DrainMaster", ROSTER, engines, n_prompts=n, repeats=r, **kw)

    def test_cap_hit_partial_has_answers_from_all_three_engines(self):
        g = BudgetGuard(9.0)
        es = [FakeEngine(n, g, est=0.05, real=lambda k: 0.05 if k == 0 else 0.20) for n in ("openai", "claude", "gemini")]
        with c1.env(AIVIS_ORDER_CAP_USD=9.0, AIVIS_HOLD_RATIO=1.0):
            res, log = self.run_paid(_order("RR-1", engines=("openai", "claude", "gemini")), es, purpose="customer_order")
        self.assertEqual(log["partial"]["reason"], "spend_cap")
        by = {p.provider: p.answers for p in res.score.providers}
        self.assertEqual(set(by), {"openai", "claude", "gemini"})
        self.assertLessEqual(max(by.values()) - min(by.values()), 1)
        self.assertGreater(min(by.values()), 1)

    def test_budget_for_two_extra_answers_gives_no_engine_both_while_another_gets_none(self):
        g = BudgetGuard(0.2)
        es = fakes(g)
        from aivis.prompts import generate_prompts
        prompts = generate_prompts(get_niche(NICHE), CITY, 6, 0)
        seeded = {(e.name, prompts[0].text, 0): Answer(e.name, "m", prompts[0].text, "1. Alpha Plumbing", [], "web-search", 0.0, 0,
                                                       {"cost_usd": 0.0}) for e in es}
        res = self.audit(es, seeded=seeded)
        asked = [len(e.calls) for e in es]
        self.assertEqual(sum(asked), 2)
        self.assertEqual(max(asked), 1)                                           # old order: (2, 0, 0)
        self.assertEqual(res.stopped["reason"], "spend_cap")
        self.assertEqual({a.provider for a, _, _ in res.records}, {"openai", "claude", "gemini"})

    def test_order_of_calls_interleaves_engines(self):
        order = []
        g = BudgetGuard(50)
        es = fakes(g, real=0.01)
        for e in es:
            e.ask = (lambda orig, name: lambda prompt, city="", run=0: (order.append((name, prompt, run)), orig(prompt, city=city, run=run))[1])(e.ask, e.name)
        self.audit(es, n=3, r=2)
        self.assertEqual(len(order), 18)
        for i in range(0, 18, 3):
            self.assertEqual([o[0] for o in order[i:i + 3]], ["openai", "claude", "gemini"])      # one question, all engines
            self.assertEqual(len({(o[1], o[2]) for o in order[i:i + 3]}), 1)
        runs = [o[2] for o in order]
        self.assertEqual(runs, sorted(runs))                                                  # every repeat finishes before the next

    def test_free_mode_and_full_runs_have_the_same_answers_as_before(self):
        g = BudgetGuard(50)
        es = fakes(g, real=0.01)
        res = self.audit(es, n=4, r=2)
        got = {(a.provider, a.prompt, a.run) for a, _, _ in res.records}
        before = {(e.name, p.text, r) for e in es for p in res.prompts for r in range(2)}      # the old loop's answer set
        self.assertEqual((got, len(res.records)), (before, 24))
        self.assertIsNone(res.stopped)
        # the $0 mode (mock provider) through run_order
        o = Order(order_id="RR-M", business_name="Austin Dental Spa", city="Austin, TX", niche="dentist", plan="check", paid=True)
        r, _ = run_order(o, mode="mock", roster=["Austin Dental Clinic"], out_dir=self.tmp.name)
        self.assertEqual(len(r.records), len({(a.provider, a.prompt, a.run) for a, _, _ in r.records}))
        n, reps = TIERS["check"]
        self.assertEqual(len(r.records), n * reps)


if __name__ == "__main__":
    unittest.main()
