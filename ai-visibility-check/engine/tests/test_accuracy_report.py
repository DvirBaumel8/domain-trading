"""R1 accuracy audit, part 2: the basic HTML report (aivis.accuracy.report). Offline; fictional data only.
Four cell types, the Gemini column, the headline, the notice A.11, escaping, citations, the correction list, the clean and
mostly-missing copy (A.12), cleanup (b) (no internal label reaches the buyer) and the PART 1 wording check over the HTML."""
import copy
import html
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "tests"))

from test_accuracy_plan import FIX, NoNetworkMixin
from test_accuracy_wording import check_text
from aivis.accuracy import matcher as M
from aivis.accuracy import report, texts
from aivis.accuracy import score as S
from aivis.accuracy.facts import validate_facts
from aivis.accuracy.scripted import ScriptedAccuracyProvider

ENGINES = ("openai", "claude", "gemini")


def golden(name):
    with open(os.path.join(FIX, "golden", name + ".json"), encoding="utf-8") as f:
        return copy.deepcopy(json.load(f))


def evaluate(g, scripts=None):
    ans = {e: dict(g["answers"][e]) for e in ENGINES}
    for (e, q), v in (scripts or {}).items():
        ans[e][q] = v
    provs = {e: ScriptedAccuracyProvider(e, ans[e], g["citations"].get(e)) for e in ENGINES}
    return S.evaluate(validate_facts(g["facts"]), g["order_id"], provs, g["asked_at"])


def text_of(page):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page)))


def flat(s):
    return re.sub(r"\s+", " ", s).strip()


class Cells(NoNetworkMixin, unittest.TestCase):
    def test_all_four_cell_types_render(self):
        g = golden("hrs-03")
        ev = evaluate(g, {("claude", "q1"): "FACTS\nbusiness: Maple Leaf Dental\ncity: Austin\nphone: none\naddress: none\n",
                          ("claude", "q4"): "Maple Leaf Dental is a dentist in Austin. Visit its website to learn more."})
        statuses = {r.cell.status for r in ev.results.values()}
        self.assertEqual(statuses, {M.RIGHT, M.DIFFERS, M.NOT_STATED, M.COULD_NOT_TELL})
        page = report.render(ev)
        for label in ("Right", "Differs", "Not stated", "Could not tell"):
            self.assertIn(f'<b class="status">{label}</b>', page)
        for cls in ("right", "differs", "notstated", "unsure"):
            self.assertIn(f'class="cell {cls}"', page)

    def test_no_differs_without_a_quote(self):
        ev = evaluate(golden("hrs-03"))
        page = report.render(ev)
        cells = re.findall(r'<td class="cell differs">(.*?)</td>', page, re.S)
        self.assertGreater(len(cells), 0)
        for c in cells:
            self.assertIn("<blockquote>", c)
            self.assertTrue(text_of(c.split("<blockquote>")[1].split("</blockquote>")[0]).strip())

    def test_no_page_marker_and_no_pdf_button(self):
        page = report.render(evaluate(golden("cln-01")))
        self.assertNotIn("<div class='page'>", page)
        self.assertNotIn("pdf", page.lower())
        self.assertIn('content="noindex,nofollow"', page)


class Headline(NoNetworkMixin, unittest.TestCase):
    def test_the_counts_exclude_gemini_and_a_gemini_only_difference_lists_nothing(self):
        g = golden("cln-01")
        ev = evaluate(g, {("gemini", "q1"): "FACTS\nbusiness: Maple Leaf Dental\ncity: Austin\nphone: (512) 555-0177\n"
                                            "address: 123 Main Street, Austin, TX 78701\n"})
        self.assertEqual(ev.counts["D"], 0)
        gem_diff = [r for r in ev.results.values() if r.engine == "gemini" and r.cell.status == M.DIFFERS]
        self.assertTrue(gem_diff)
        page = report.render(ev)
        self.assertNotIn(texts.CORRECT_IT_TITLE, page)
        self.assertIn('<b class="status">Differs</b>', page)                  # shown in the Gemini column
        self.assertIn(flat(texts.headline(ev.counts, ev.asked_at)[0]), flat(text_of(page)))

    def test_clean_copy_equals_a12(self):
        ev = evaluate(golden("cln-01"))
        plain = flat(text_of(report.render(ev)))
        d = dict(ev.counts, date="12 Dec 2026")
        self.assertIn(flat(texts.HEADLINE_TEMPLATE.format(**d)), plain)
        self.assertIn(flat(texts.CLEAN_TEMPLATE.format(**d)), plain)
        self.assertEqual(ev.counts, {"R": 26, "D": 0, "N": 0, "T": 0, "C": 26})

    def test_mostly_not_stated_copy_equals_a12(self):
        ev = evaluate(golden("cln-03"))
        self.assertEqual((ev.counts["D"], ev.counts["N"]), (0, 14))
        plain = flat(text_of(report.render(ev)))
        d = dict(ev.counts, date="12 Dec 2026", NT=ev.counts["N"] + ev.counts["T"])
        self.assertIn(flat(texts.NOT_CLEAN_TEMPLATE.format(**d)), plain)
        self.assertNotIn("No assistant gave an answer that differs", plain)
        self.assertIn("That is not a clean result.", plain)

    def test_the_date_is_the_stored_ask_time(self):
        ev = evaluate(golden("cln-01"))
        self.assertIn("12 Dec 2026, 11:18 UTC+02:00", text_of(report.render(ev)))


class FixedTexts(NoNetworkMixin, unittest.TestCase):
    def test_notice_a11_is_in_every_report_character_for_character(self):
        for name in ("cln-01", "hrs-03", "ent-01", "nob-01"):
            ev = evaluate(golden(name))
            self.assertIn(flat(texts.notice(ev.asked_at)), flat(text_of(report.render(ev))), name)
        self.assertIn("Factual statements in AI answers should not be relied on without checking them.", texts.notice("2026-12-12T11:18:00+02:00"))

    def test_gemini_header_and_note_are_exact(self):
        page = report.render(evaluate(golden("cln-01")))
        self.assertIn(f"<th>{texts.GEMINI_HEADER}</th>", page)
        self.assertIn(flat(texts.GEMINI_NOTE), flat(text_of(page)))
        self.assertEqual(texts.GEMINI_HEADER, "Gemini (API, no web search)")

    def test_answer_label_and_method_and_scope(self):
        plain = flat(text_of(report.render(evaluate(golden("cln-01")))))
        for e in ("ChatGPT", "Claude", "Gemini"):
            self.assertIn(texts.ANSWER_LABEL.format(engine=e), plain)
        self.assertIn(texts.NOT_INCLUDED_LINE, plain)
        self.assertIn(texts.WHAT_THIS_IS_NEUTRAL, plain)
        self.assertNotIn("$149", plain)
        self.assertNotIn("$99", plain)


class Escaping(NoNetworkMixin, unittest.TestCase):
    EVIL = ("Maple Leaf Dental <script>alert(1)</script> is at 123 Main Street.\n\nFACTS\nbusiness: Maple Leaf Dental\n"
            "city: Austin\nphone: (512) 555-0142\naddress: 123 Main Street, Austin, TX 78701\n")

    def test_script_and_javascript_are_escaped_or_dropped(self):
        g = golden("cln-01")
        g["citations"] = {"openai": {"q1": ["javascript:alert(1)", "data:text/html,x", "https://www.example.com/a?b=1&c=\"2\"",
                                            "ftp://x.example.com/f"]}}
        ev = evaluate(g, {("openai", "q1"): self.EVIL})
        page = report.render(ev)
        self.assertNotIn("<script", page.lower())
        self.assertNotIn("javascript:", page.lower())
        self.assertNotIn("data:text", page)
        self.assertNotIn("ftp://", page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)

    def test_citations_are_links_for_chatgpt_and_claude_and_never_for_gemini(self):
        g = golden("cln-01")
        g["citations"] = {e: {"q1": ["https://www.example.com/page?x=1&y=2"]} for e in ENGINES}
        ev = evaluate(g)
        page = report.render(ev)
        links = re.findall(r'<a href="(https://www\.example\.com/page[^"]*)" rel="([^"]*)"', page)
        self.assertGreaterEqual(len(links), 2)
        for href, rel in links:
            self.assertEqual(rel, "noopener noreferrer nofollow")
            self.assertIn("&amp;", href)
        gem = page.split("Gemini")[-1]
        self.assertNotIn("example.com/page", gem.split("How this was checked")[0].split("What each assistant said")[-1].split("<h3>Gemini")[-1])
        self.assertFalse([r for r in ev.results.values() if r.engine == "gemini" and r.citations])

    def test_typed_values_are_escaped(self):
        g = golden("cln-01")
        g["facts"]["business_name"] = "Smith & Sons <b>Dental</b>"
        ev = evaluate(g)
        page = report.render(ev)
        self.assertNotIn("<b>Dental</b>", page)
        self.assertIn("Smith &amp; Sons Dental", page)


class Corrections(NoNetworkMixin, unittest.TestCase):
    def differing(self):
        g = golden("cln-01")
        g["facts"] = dict(g["facts"], phone="(512) 555-0199", website="https://www.other-example.com")
        return g

    def test_list_is_shown_only_with_a_difference_and_follows_the_score_order(self):
        ev = evaluate(self.differing())
        self.assertGreater(ev.counts["D"], 0)
        page = report.render(ev)
        sec = page.split(f"<h2>{texts.CORRECT_IT_TITLE}</h2>")[1].split("</ol>")[0]
        order = re.findall(r"<li><b>([^<]+)</b>: Correct this on: Google Business Profile", sec)
        self.assertEqual(order, [report.fact_label(c["fact"], ev.facts) for c in ev.corrections])
        self.assertIn(texts.CHATGPT_BETA_LINE, page)
        self.assertIn(f"<h2>{texts.DIFFERENT_ANSWER_TITLE}</h2>", page)
        self.assertNotIn(texts.CORRECT_IT_TITLE, report.render(evaluate(golden("cln-01"))))
        self.assertNotIn(texts.CHATGPT_BETA_LINE, report.render(evaluate(golden("cln-01"))))


class BuyerNotes(NoNetworkMixin, unittest.TestCase):
    """Cleanup (b): the internal notes of texts.py never reach the buyer as jargon."""
    RAW = (texts.NOTE_NO_BLOCK, texts.NOTE_CHANGED, texts.NOTE_DISAGREE)

    def pages(self):
        out = {}
        out["no-block"] = report.render(evaluate(golden("nob-01")))
        g = golden("hrs-03")
        wrong = g["answers"]["openai"]["q2"]
        wrong = wrong[0] if isinstance(wrong, list) else wrong
        right = golden("cln-01")["answers"]["openai"]["q2"]
        out["changed"] = report.render(evaluate(g, {("openai", "q2"): (wrong, right)}))
        out["full"] = report.render(evaluate(golden("hrs-05")))
        out["entity"] = report.render(evaluate(golden("ent-01")))
        out["empty"] = report.render(evaluate(golden("cln-01"), {(e, q): None for e in ENGINES for q in ("q1", "q2", "q3", "q4")}))
        return out

    def test_the_three_notes_are_mapped_to_the_words_of_the_cr(self):
        self.assertEqual(report.note_text(texts.NOTE_NO_BLOCK),
                         "Could not tell: the answer did not give this fact in a form we could check")
        self.assertEqual(report.note_text(texts.NOTE_CHANGED), "Could not tell: the two answers did not agree")
        self.assertEqual(report.note_text(texts.NOTE_DISAGREE), "Could not tell: the answers about this day did not agree")
        self.assertEqual(report.note_text(texts.NOTE_OTHER_BUSINESS), texts.NOTE_OTHER_BUSINESS)
        self.assertEqual(report.note_text(texts.NOTE_NO_ANSWER), texts.NOTE_NO_ANSWER)

    def test_no_internal_label_in_any_rendered_report(self):
        pages = self.pages()
        self.assertIn("the answer did not give this fact in a form we could check", pages["no-block"])
        self.assertIn("the two answers did not agree", pages["changed"])
        for name, page in pages.items():
            plain = text_of(page)
            self.assertNotIn("FACTS", plain, name)
            self.assertNotRegex(plain, r"(?i)\bblock\b", name)
            for raw in self.RAW + ("answers disagree", "q2+q3", "COULD_NOT_TELL", "NOT_STATED", "model-memory", "no_script"):
                self.assertNotIn(raw, page, (name, raw))
            self.assertNotRegex(page, r"hours_(mon|tue|wed|thu|fri|sat|sun)|service_\d|\bq[1-4]\b", name)

    def test_the_wording_check_runs_over_a_full_and_an_empty_report(self):
        pages = self.pages()
        for name, page in pages.items():
            check_text(page, "report " + name)
        self.assertIn("No answer received", pages["empty"])


class PartialPage(NoNetworkMixin, unittest.TestCase):
    def test_partial_note_names_the_missing_assistant_and_links_the_policy(self):
        ev = evaluate(golden("cln-01"))
        partial = {"reason": "engine_unavailable", "missing": ["claude"], "usable": ["openai", "gemini"]}
        partial["note"] = report.partial_note(partial)
        page = report.render(ev, partial=partial)
        self.assertIn("Partial report: Claude could not answer after we retried, so this report shows ChatGPT and Gemini only.", page)
        self.assertIn('<a href="/refunds.html">refund policy</a>', page)
        check_text(page, "partial report")
        stop = {"reason": "spend_cap", "missing": ["gemini"], "usable": ["openai", "claude"]}
        self.assertIn("reached its time or cost limit", report.partial_note(stop))


if __name__ == "__main__":
    unittest.main()
