"""R1 accuracy audit, parts 1 and 3: the wording rules of Appendix A.3 and every customer-facing text constant of aivis.accuracy.texts.
`check_text(text, where)` is the helper PART 3 reuses on the page, the form, the PDF text, the email, the status page and the
Polar name and description. Offline; imports only aivis.accuracy.texts (and ast-reads test_agency_wording.py)."""
import ast
import html as _html
import os
import pathlib
import re
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))

from aivis.accuracy import texts

BANNED_BASE = ("resell", "credits", "wallet", "balance", "reseller program", "marketplace", "lead generation",
               "prospect", "pitch", "outreach", "cold email", "top up", "revenue share", "white-label", "white label", "wholesale")
BANNED = BANNED_BASE + ("we fix", "we will fix", "fix it for you", "done-for-you", "done for you", "guarantee",
                        "guaranteed ranking", "reviewed by a person", "reviewed by our team", "hand-checked", "hand-done")
BANNED_WORD = ("earn",)       # whole word only ("learn" is fine)
NEVER = ("within minutes", "pre-order", "coming soon", "waitlist", "most owners", "no other tool", "soci", "55.6")
ENGINE_WORDS = ("chatgpt", "claude", "gemini", "openai", "anthropic", "google")
FAULT_WORDS = ("wrong", "incorrect", "error")


def text_of(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).lower()


def check_text(text, where, allow_engine_fault=False):
    """Fail on any banned word (substring, lower-cased: 'outreach' and 'guarantee' fail even inside a 'no X' sentence), on
    'earn' as a whole word, on wrong/incorrect/error within 40 characters of an assistant or vendor name, on the never-say
    strings, on 'Different' as a label, and on 'email' used as a delivery channel."""
    low = text_of(text)
    for w in BANNED:
        assert w not in low, f"{where}: banned {w!r}"
    for w in BANNED_WORD:
        assert re.search(rf"\b{w}\b", low) is None, f"{where}: banned word {w!r}"
    for w in NEVER:
        assert w not in low, f"{where}: never say {w!r}"
    if not allow_engine_fault:
        for f in FAULT_WORDS:
            for m in re.finditer(rf"\b{f}\b", low):
                window = low[max(0, m.start() - 40): m.end() + 40]
                for e in ENGINE_WORDS:
                    assert e not in window, f"{where}: {f!r} within 40 characters of {e!r}"
    assert not re.search(r"\bdifferent\b\s*(?:\(|:|$)", low) or "different answer" in low, f"{where}: label must be 'Differs'"
    assert not re.search(r"(?:delivered|sent|arrives?|reaches you|will email you|emailed to you)[^.]{0,40}\bemail\b|\bby email\b|"
                         r"\bwe email\b", low), f"{where}: email is not a delivery channel"


def _boom(*a, **k):
    raise AssertionError("network")


class Wording(unittest.TestCase):
    def setUp(self):       # the CR's no-network guard
        for target in ("urllib.request.urlopen", "socket.socket.connect", "socket.create_connection",
                       "http.client.HTTPConnection.request", "http.client.HTTPSConnection.request"):
            p = mock.patch(target, side_effect=_boom)
            p.start()
            self.addCleanup(p.stop)

    def test_banned_tuple_matches_the_agency_wording_test(self):
        src = pathlib.Path(HERE, "test_agency_wording.py").read_text(encoding="utf-8")
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "BANNED":
                self.assertEqual(tuple(ast.literal_eval(node.value)), BANNED_BASE)
                break
        else:
            self.fail("BANNED not found")
        self.assertEqual(len(BANNED), 27)

    def test_every_text_passes(self):
        self.assertGreater(len(texts.REPORT_TEXTS), 20)
        for name, t in texts.REPORT_TEXTS.items():
            check_text(t, name)

    def test_rendered_headlines_and_notice_pass(self):
        iso = "2026-12-12T11:18:00+02:00"
        for c in ({"R": 20, "D": 3, "N": 2, "T": 1, "C": 26}, {"R": 24, "D": 0, "N": 1, "T": 1, "C": 26}, {"R": 12, "D": 0, "N": 9, "T": 5, "C": 26}):
            for t in texts.headline(c, iso):
                check_text(t, "headline")
        check_text(texts.notice(iso), "notice")

    def test_the_checker_fails_what_it_should(self):
        for bad in ("Our outreach is none", "no guarantee here", "we fix it", "You can earn more", "wrong answer from ChatGPT",
                    "Google gave an incorrect answer", "there was an error in the Claude reply", "delivered by email",
                    "coming soon", "Different", "most owners", "SOCi says", "55.6% of them", "a wallet", "done-for-you"):
            with self.assertRaises(AssertionError, msg=bad):
                check_text(bad, "probe")
        check_text("You can learn more. Differs means the answer differs from what you typed.", "ok")

    def test_label_is_differs(self):
        self.assertEqual(texts.STATUS_LABELS["DIFFERS"], "Differs")
        for t in texts.REPORT_TEXTS.values():
            self.assertNotIn("Different:", t)
        self.assertEqual(texts.CORRECT_IT_TITLE, "Where to correct it")
        self.assertEqual(texts.DIFFERENT_ANSWER_TITLE, "Where the different answer came from")

    def test_verbatim_appendix_texts(self):
        self.assertEqual(texts.PAGE_PROMISE, "Your report appears on a private page, usually within hours; the link is on your status page. "
                         "If we have not delivered it within 5 business days after payment and your completed form, you get a full refund.")
        self.assertTrue(texts.NOT_INCLUDED_LINE.startswith("This is an automated report generated by our software. It does not change any listing"))
        self.assertTrue(texts.NOT_INCLUDED_LINE.endswith("It does not promise any ranking or that a correction will change what an assistant says."))
        self.assertTrue(texts.POLAR_DESCRIPTION.startswith("Automated report generated by our software. You type your US business's name"))
        self.assertTrue(texts.POLAR_DESCRIPTION.endswith("One-time purchase. Not a ranking, not consulting."))
        self.assertTrue(texts.CONSENT_TEXT.startswith("I own this business or am authorised to ask for this check."))
        self.assertTrue(texts.WHAT_THIS_IS_NEUTRAL.startswith("This checks whether ChatGPT, Claude and Gemini state the facts you typed"))
        self.assertNotIn("$149", texts.WHAT_THIS_IS_NEUTRAL)
        self.assertNotIn("$99", texts.WHAT_THIS_IS_NEUTRAL)
        self.assertIn("$149 AI Visibility Check", texts.WHAT_THIS_IS_NAMED)
        self.assertEqual(texts.ACCURACY_NAME, "AI Accuracy Audit")

    def test_no_text_says_email_is_how_the_report_arrives(self):
        self.assertNotIn("email", texts.PAGE_PROMISE.lower())
        self.assertNotIn("email", texts.POLAR_DESCRIPTION.lower())

    def test_wrong_near_a_vendor_in_the_notice_is_outside_forty_characters(self):
        low = texts.NOTICE_TEMPLATE.lower()
        i = low.index("wrong")
        self.assertGreater(low.index("openai") - (i + 5), 40)
        check_text(texts.NOTICE_TEMPLATE, "notice")


# ---------------------------------------------------------------------------------------------------------------------
# Part 3: the same rules over everything a buyer can read: the page, the form, the sample (HTML and PDF text), the buyer email,
# the status page, the Polar name and description, every constant of accuracy_copy and the rendered legal insertions.
# The site-test modules are imported lazily, so the engine tests that import check_text from here stay light.
# ---------------------------------------------------------------------------------------------------------------------
JARGON = (re.compile(r"\bFACTS\b"), re.compile(r"\bblocks?\b", re.I))
# the only sentences that may hold the word "email" together with deliver / send / ready / appears: a form field in A.8 and the
# sentence of A.9 saying what is NOT sent to the assistants
EMAIL_OK = ("if we do not deliver your ai accuracy audit report within 5 business days",     # a form field in A.8
            "we do not send them the phone number",                                          # A.9: what is NOT sent to the assistants
            "we did not send the phone number",                                              # the method box of the report
            "we keep an ai accuracy audit report and its details for 12 months after delivery")   # A.9: the address to ask for deletion
DELIVERY_WORDS = re.compile(r"\b(deliver\w*|arrive\w*|sent|send|ready|appears?)\b", re.I)


def plain(html_text):
    """Visible text of an HTML string: tags dropped, entities decoded, whitespace folded, lower-cased."""
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", html_text))).strip().lower()


def sentences(text):
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n+", text.replace("\r", "")) if x.strip()]


def check_buyer_text(text, where, allow_engine_fault=False):
    check_text(text, where, allow_engine_fault=allow_engine_fault)
    for j in JARGON:
        assert j.search(text) is None, f"{where}: internal word {j.pattern!r}"
    for sent in sentences(text):
        if re.search(r"\bemail\b", sent, re.I) and DELIVERY_WORDS.search(sent):
            low = re.sub(r"\s+", " ", sent.lower())
            assert any(ok in low for ok in EMAIL_OK), f"{where}: email as a delivery channel: {sent!r}"


class PartThreeWording(unittest.TestCase):
    def setUp(self):
        import test_accuracy_intake as T
        self.T = T
        self._acc = type("X", (T.AccBase,), {"runTest": lambda s: None})("runTest")
        self._acc.setUp()
        self.addCleanup(self._acc.doCleanups)
        os.environ["AIVIS_ACCURACY_LINK"] = T.LINK
        import accuracy_copy
        import build_accuracy_sample
        import test_accuracy_pdf as P
        self.C, self.B, self.P = accuracy_copy, build_accuracy_sample, P

    def get(self, path):
        return self.T.http("GET", path)[2].decode("utf-8")

    def test_the_page_passes_with_the_one_quoted_third_party_line_checked_on_its_own(self):
        page = self.get("/accuracy.html")
        ev = self.C.EVIDENCE_LINE.lower()
        self.assertIn(ev, plain(page))
        check_buyer_text(plain(page).replace(ev, ""), "accuracy.html")
        # A.4 verbatim line: "the phone number was wrong in 30.09% of ChatGPT results" is the source's own finding, named with its
        # source, date and sample size. It is the one place the 'wrong near an assistant' rule is lifted, and nothing else is.
        check_buyer_text(self.C.EVIDENCE_LINE, "evidence line", allow_engine_fault=True)
        hits = [m.group(0) for m in re.finditer(r"\b(wrong|incorrect|error)\b", ev)]
        self.assertEqual(hits, ["wrong"])

    def test_the_form_passes(self):
        page = self.get("/accuracy.html")
        form = re.search(r"<form.*?</form>", page, re.S).group(0)
        check_buyer_text(plain(form), "form")

    def test_the_unavailable_page_passes(self):
        os.environ.pop("AIVIS_ACCURACY_LINK")
        page = self.get("/accuracy.html")
        self.assertIn("This service is not available yet.", page)
        check_buyer_text(plain(page).replace(self.C.EVIDENCE_LINE.lower(), ""), "accuracy.html (not available)")

    def test_the_sample_html_and_pdf_text_pass(self):
        html_, pdf, acc = self.B.build_files()
        check_buyer_text(plain(html_), "sample html")
        check_buyer_text(" ".join(self.P.pdf_pages(pdf)), "sample pdf text")
        check_buyer_text(plain(self.get("/sample-accuracy.html")), "served sample")

    def test_the_report_html_and_pdf_pass_for_a_full_and_an_empty_report(self):
        from aivis.accuracy import report, report_pdf
        ev = self.B.evaluation()
        check_buyer_text(plain(report.render(ev)), "report html")
        empty = dict(self.B.build_files()[2], cells=[], answers=[], corrections=[], counts={"R": 0, "D": 0, "N": 0, "T": 0, "C": 0},
                     headline=texts.headline({"R": 0, "D": 0, "N": 0, "T": 0, "C": 0}, self.B.ASKED_AT))
        check_buyer_text(" ".join(self.P.pdf_pages(report_pdf.build(empty))), "empty report pdf")

    def test_the_buyer_email_passes(self):
        sub, body = self.C.EMAIL_SUBJECT, self.C.email_text("https://avc.example.test/r/token", "support@example.test")
        self.assertEqual(sub, "Your AI Accuracy Audit report is ready")
        check_buyer_text(sub, "email subject")
        check_buyer_text(body, "email text")

    def test_the_status_page_passes(self):
        oid, token, page, acc = self.P._store_ready(self._acc)
        status = self.get(f"/status/{token}")
        check_buyer_text(plain(status), "status page")
        self.assertIn("What you are looking at", status)

    def test_the_site_copy_constants_equal_the_engine_texts(self):
        C = self.C
        for mine, theirs in ((C.ACCURACY_NAME, texts.ACCURACY_NAME), (C.ACCURACY_POLAR_DESCRIPTION, texts.POLAR_DESCRIPTION),
                             (C.PAGE_PROMISE, texts.PAGE_PROMISE), (C.NOT_INCLUDED_LINE, texts.NOT_INCLUDED_LINE),
                             (C.WHAT_THIS_IS, texts.WHAT_THIS_IS_NEUTRAL), (C.CONSENT_LABEL, texts.CONSENT_TEXT),
                             (C.NOTHING_DIFFERENT_LINE, texts.SALES_NOTHING_DIFFERENT), (C.GEMINI_NOTE, texts.GEMINI_NOTE)):
            self.assertEqual(mine, theirs)
        self.assertNotEqual(C.WHAT_THIS_IS, texts.WHAT_THIS_IS_NAMED)

    def test_the_polar_name_and_description_pass(self):
        self.assertEqual(self.C.ACCURACY_NAME, "AI Accuracy Audit")
        self.assertEqual(self.C.ACCURACY_POLAR_DESCRIPTION, texts.POLAR_DESCRIPTION)
        check_buyer_text(self.C.ACCURACY_NAME, "polar name")
        check_buyer_text(self.C.ACCURACY_POLAR_DESCRIPTION, "polar description")

    def test_every_constant_of_accuracy_copy_passes(self):
        got = self.C.all_texts()
        self.assertGreater(len(got), 25)
        for name, t in got.items():
            check_buyer_text(re.sub(r"<[^>]+>", " ", t), name, allow_engine_fault=name == "EVIDENCE_LINE")

    def test_every_page_swap_text_passes(self):
        for k, v in self.C.tokens().items():
            check_buyer_text(plain(v), k.decode(), allow_engine_fault=k == b"{{ACC_EVIDENCE}}")
        for name in ("/refunds.html", "/terms.html", "/privacy.html"):
            page = self.get(name)
            inserted = [self.C.REFUNDS_SECTION, self.C.REFUNDS_PARA_ADD] if name == "/refunds.html" else \
                [self.C.TERMS_PARAGRAPH] if name == "/terms.html" else \
                [self.C.PRIVACY_ITEM, self.C.PRIVACY_AI_ADD, self.C.PRIVACY_RETENTION]
            for t in inserted:
                self.assertIn(t.strip(), page)
                check_buyer_text(plain(t), name + " insertion")

    def test_the_never_strings_are_absent_from_every_served_page_text(self):
        for path in ("/accuracy.html", "/sample-accuracy.html"):
            low = plain(self.get(path)).replace(self.C.EVIDENCE_LINE.lower(), "")
            for w in NEVER + ("pre-order", "coming soon", "waitlist"):
                self.assertNotIn(w, low, path)

    def test_the_checker_catches_the_new_rules(self):
        for bad in ("The FACTS block is missing", "We will email you the report when it is ready.", "The report is sent by email.",
                    "Your report is delivered to your email address."):
            with self.assertRaises(AssertionError, msg=bad):
                check_buyer_text(bad, "probe")
        check_buyer_text("Questions? Email us. We store your email address.", "ok")


if __name__ == "__main__":
    unittest.main()
