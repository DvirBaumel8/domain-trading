import os, re
import texts
from tests.base import Base

FORBIDDEN = re.compile(r"highlevel|high level|\bghl\b|sub-?account|agenc|location", re.I)
PROMISES = re.compile(r"guarantee|\brank|#1\b|number one|top spot|first page|will (get|increase|improve)|boost your", re.I)
HERE = os.path.dirname(os.path.abspath(__file__))


class TestCopy(Base):
    def all_client_text(self):
        inst = self.store.installer("inst1")
        per = [{"question": "Q?", "named": True, "others": []}, {"question": "Q2?", "named": False, "others": ["Other Co"]}]
        out = [texts.form_page(inst), texts.form_page(inst, "msg"), texts.result_page(inst, "Biz", 50, per, "https://x/r/1"),
               texts.error_page(inst, texts.MSG["failed"]), texts.crm_note("Biz", 50, per, "https://x/r/1"), texts.VARY_NOTE, texts.DEFAULT_TAG,
               *texts.MSG.values(), *texts.default_questions("dentist", "Raleigh"), *texts.default_questions("", "")]
        out.append(self.post_form()[1].body.decode())
        out.append(self.post_form(email="z@x.co", business="Nobody Inc")[1].body.decode())
        for ip, w in (("1.1.1.1", None),):
            os.environ["AUDIT_IP_DAILY"] = "1"
            out.append(self.post_form(email="q@x.co", ip="1.1.1.1")[1].body.decode())
            out.append(self.post_form(email="q2@x.co", ip="1.1.1.1")[1].body.decode())
        with open(os.path.join(HERE, "..", "listing", "LISTING.md"), encoding="utf-8") as f:
            out.append(f.read())
        return out

    def test_7_no_forbidden_words(self):                        # test 7
        for t in self.all_client_text():
            self.assertIsNone(FORBIDDEN.search(t), FORBIDDEN.search(t) and FORBIDDEN.search(t).group(0))

    def test_7_no_ranking_promises_and_answers_vary(self):
        for t in self.all_client_text():
            m = PROMISES.search(t)
            self.assertIsNone(m, m and m.group(0))
        self.assertIn("answers vary", self.post_form()[1].body.decode().lower())
        self.assertIn("answers vary", texts.crm_note("B", 1, [], "u").lower())

    def test_7_distinct_from_tracker_and_monitoring(self):
        with open(os.path.join(HERE, "..", "listing", "LISTING.md"), encoding="utf-8") as f:
            listing = f.read()
        self.assertEqual(texts.PRODUCT, "AI Visibility Prospect Audit")
        self.assertNotIn("tracker", texts.PRODUCT.lower())
        self.assertNotIn("tracker", listing.lower())
        for word in ("weekly", "daily check", "trend", "monitor"):
            self.assertNotIn(word, re.sub(r"does not watch.*?business\.", "", listing, flags=re.S).lower(), word)
        self.assertIn("one-time", listing.lower())
