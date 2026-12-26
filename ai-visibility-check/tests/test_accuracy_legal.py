"""R1 accuracy audit, part 3: the legal wording is inserted at render time, only with AVC_ACCURACY=1, exactly where Appendix A
says, verbatim (compared to the constants and to tests/fixtures/accuracy/appendix_a.json, a copy of the appendix made by a
script). Each anchor occurs once in its raw file and, for the two privacy anchors, once in the rendered page too. Offline."""
import json
import os
import re
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "site"))
from test_accuracy_intake import AccBase, http  # noqa: E402
import accuracy_copy as C  # noqa: E402
import accuracy_purge  # noqa: E402
import freemium  # noqa: E402
import monthly_copy  # noqa: E402
import server  # noqa: E402

SITE = os.path.join(HERE, "..", "site")
APPX = json.load(open(os.path.join(HERE, "fixtures", "accuracy", "appendix_a.json"), encoding="utf-8"))


def raw(name):
    with open(os.path.join(SITE, name), "rb") as f:
        return f.read()


def served(path):
    code, _, body = http("GET", path)
    assert code == 200, (path, code)
    return body.decode("utf-8")


class Anchors(unittest.TestCase):
    def test_each_anchor_occurs_exactly_once_in_its_raw_page(self):
        for name, anchors in {
                "refunds.html": (C.REFUNDS_PARA_ANCHOR, C.REFUNDS_SECTION_ANCHOR),
                "terms.html": (C.TERMS_ANCHOR,),
                "privacy.html": (server.PRIVACY_ANCHOR, C.PRIVACY_PARA_ANCHOR, C.PRIVACY_AI_ANCHOR)}.items():
            for a in anchors:
                self.assertEqual(raw(name).count(a), 1, (name, a))

    def test_the_two_privacy_anchors_are_unchanged_and_shared(self):
        self.assertEqual(server.PRIVACY_ANCHOR, b"<li><b>Free check:</b>")
        self.assertEqual(freemium.PRIVACY_ANCHOR, server.PRIVACY_ANCHOR)
        self.assertEqual(monthly_copy.PRIVACY_PARA_ANCHOR, b"unless we must keep it by law.</p>")
        self.assertEqual(C.PRIVACY_PARA_ANCHOR, monthly_copy.PRIVACY_PARA_ANCHOR)
        self.assertEqual(C.REFUNDS_PARA_ANCHOR, monthly_copy.REFUNDS_PARA_ANCHOR)
        self.assertEqual(C.REFUNDS_SECTION_ANCHOR, monthly_copy.REFUNDS_SECTION_ANCHOR)

    def test_the_terms_anchor_is_the_heading_right_after_the_one_paragraph_of_the_service(self):
        t = raw("terms.html").decode()
        i = t.index("<h2>The service</h2>")
        j = t.index("<h2>", i + 5)
        self.assertEqual(t[j:].split("\n")[0], C.TERMS_ANCHOR.decode())
        self.assertEqual(t[i:j].count("<p>"), 1)

    def test_the_files_on_disk_do_not_hold_the_wording(self):
        for name in ("refunds.html", "terms.html", "privacy.html"):
            self.assertNotIn(b"AI Accuracy Audit", raw(name), name)

    def test_the_constants_equal_the_appendix(self):
        self.assertEqual(C.REFUNDS_PARA_ADD, APPX["refunds_scope_add"])
        self.assertEqual(C.REFUNDS_SECTION, APPX["refunds_section"])
        self.assertEqual(C.PRIVACY_ITEM, APPX["privacy_item"])
        self.assertEqual(C.PRIVACY_AI_ADD, APPX["privacy_ai_add"])
        self.assertEqual(C.PRIVACY_RETENTION, APPX["privacy_retention"])
        self.assertEqual(C.PHONE_LINE, APPX["phone_line"])
        self.assertEqual(C.CONSENT_LABEL, APPX["consent_label"])
        self.assertEqual(C.TERMS_PARAGRAPH, APPX["terms_paragraph"])


class FlagOnRefunds(AccBase):
    def test_the_scope_sentence_and_the_section_are_in_place(self):
        page = served("/refunds.html")
        scope = ('Everything below that says "Check" or "report" applies to it.' + APPX["refunds_scope_add"] + "</p>")
        self.assertEqual(page.count(scope), 1)
        self.assertEqual(page.count(APPX["refunds_section"]), 1)
        self.assertEqual(page.count("<h2>What we do not refund</h2>"), 1)
        self.assertIn(APPX["refunds_section"] + "<h2>What we do not refund</h2>", page)
        self.assertLess(page.index("<h2>If we don't deliver</h2>"), page.index(APPX["refunds_section"]))

    def test_the_existing_refund_text_is_still_there(self):
        page, base = served("/refunds.html"), raw("refunds.html").decode()
        for para in (x for x in re.findall(r"<p>.*?</p>", base) if "{{" not in x):
            self.assertTrue(para in page or para.replace("</p>", APPX["refunds_scope_add"] + "</p>") in page, para[:60])

    def test_with_the_monthly_wording_on_too_both_sections_are_there_once(self):
        with mock.patch.dict(os.environ, {"AVC_MONTHLY": "1", "AIVIS_MONTHLY_EFFECTIVE": "2026-12-01"}):
            page = served("/refunds.html")
        self.assertEqual(page.count(APPX["refunds_section"]), 1)
        self.assertEqual(page.count(APPX["refunds_scope_add"]), 1)
        self.assertEqual(page.count(monthly_copy.REFUNDS_PARA_ADD), 1)
        self.assertIn("The monthly plan (", page)


class FlagOnTerms(AccBase):
    def test_the_paragraph_follows_the_one_paragraph_of_the_service(self):
        page, base = served("/terms.html"), raw("terms.html").decode()
        self.assertEqual(page.count(APPX["terms_paragraph"]), 1)
        service = re.search(r"<h2>The service</h2>\n(<p>.*?</p>)\n", page, re.S).group(1)
        self.assertIn(service + "\n\n" + APPX["terms_paragraph"] + "<h2>No guaranteed results</h2>", page.replace("\n\n<p>", "\n\n<p>"))
        self.assertIn("We may refuse or cancel an order that we cannot fulfil (for example, outside the United States) and refund you.", page)
        self.assertIn("We may refuse or cancel an order that we cannot fulfil", base)


class FlagOnPrivacy(AccBase):
    ITEMS = ("<li><b>Free check:</b>",)

    def setUp(self):        # the whole file's items are served only with the free check on (paid_only.py changes two of them)
        super().setUp()
        p = mock.patch.dict(os.environ, {"AVC_FREE_CHECK": "1"}); p.start(); self.addCleanup(p.stop)

    def test_the_item_is_last_in_what_we_collect_and_the_old_items_keep_their_order(self):
        base = raw("privacy.html").decode()
        old = re.findall(r"<li>.*?</li>", base)
        page = served("/privacy.html")
        new = re.findall(r"<li>.*?</li>\n?", page)
        self.assertEqual([x.strip() for x in new[:-1]], old)
        self.assertEqual(new[-1], APPX["privacy_item"])
        pos = [page.index(x) for x in old] + [page.index(APPX["privacy_item"])]
        self.assertEqual(pos, sorted(pos))
        i = page.index(APPX["privacy_item"])
        self.assertTrue(page[i + len(APPX["privacy_item"]):].startswith("</ul>"))

    def test_with_every_other_item_on_the_order_is_unchanged_and_ours_is_last(self):
        env = {"AVC_FREEMIUM_UI": "1", "AVC_TRACK": "1", "AVC_MONTHLY": "1", "AIVIS_MONTHLY_EFFECTIVE": "2026-12-01"}
        with mock.patch.dict(os.environ, env):
            page = served("/privacy.html")
        items = re.findall(r"<li><b>(.*?)</b>", page)
        self.assertEqual(items[-1], "AI Accuracy Audit:")
        self.assertEqual(items.count("AI Accuracy Audit:"), 1)
        self.assertIn("Free check:", items)
        self.assertIn("Monthly plan:", items)
        self.assertLess(items.index("Monthly plan:"), items.index("AI Accuracy Audit:"))

    def test_anchors_occur_once_in_the_rendered_page_too(self):
        page = served("/privacy.html").encode()
        self.assertEqual(page.count(server.PRIVACY_ANCHOR), 1)
        self.assertEqual(page.count(C.PRIVACY_PARA_ANCHOR), 1)
        for item in re.findall(rb"<li>.*?</li>", raw("privacy.html")):
            self.assertEqual(page.count(item), 1, item[:50])

    def test_the_two_sentences_and_their_places(self):
        page = served("/privacy.html")
        ai = "Answers from those systems vary and can include names of other businesses." + APPX["privacy_ai_add"] + "</p>"
        self.assertEqual(page.count(ai), 1)
        keep = "unless we must keep it by law.</p>\n<p>" + APPX["privacy_retention"].strip() + "</p>"
        self.assertEqual(page.count(keep), 1)
        self.assertLess(page.index("<h2>How long we keep it</h2>"), page.index(keep))
        self.assertLess(page.index(keep), page.index("<h2>Where we are</h2>"))

    def test_the_retention_words_match_what_the_purge_enforces(self):
        self.assertEqual(accuracy_purge.UNPAID_DAYS, 30)
        self.assertEqual(accuracy_purge.DELIVERED_DAYS, 365)
        self.assertIn("30 days", APPX["privacy_item"])
        self.assertIn("12 months after delivery", APPX["privacy_retention"])
        page = served("/privacy.html")
        added = APPX["privacy_item"] + APPX["privacy_ai_add"] + APPX["privacy_retention"]
        self.assertEqual(sorted(set(re.findall(r"\b(\d+) (?:days|months)\b", added))), ["12", "30"])
        low = added.lower()
        for word in ("failed", "refunded", "refund"):
            self.assertNotIn(word, low)
        self.assertIn("12 months after delivery", page)
        self.assertNotIn("within 30 days unless we must keep them by law", page)      # the no-purge fallback is not used


class FlagOnOtherPages(AccBase):
    def test_other_pages_get_none_of_it(self):
        for p in ("/index.html", "/more.html", "/faq.html", "/thanks.html"):
            code, _, body = http("GET", p)
            if code == 200:
                self.assertNotIn(b"AI Accuracy Audit", body, p)


if __name__ == "__main__":
    unittest.main()
