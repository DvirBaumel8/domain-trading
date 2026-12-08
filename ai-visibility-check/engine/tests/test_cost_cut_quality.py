"""CR-AVC-COST-CUT part 1, quality replay (T2, T3, T4) on the anonymised 180-answer Raleigh order. Stored data only:
no network, no paid call, no model. The bars are the CR's; the measured numbers are in the comments."""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from aivis import compare as cmp

FIXTURE = os.path.join(HERE, "fixtures", "golden", "raleigh-paid-180-anon.json")


def rows(fx, pred=lambda r: True):
    return cmp._rows({"records": [r for r in fx["records"] if pred(r)]})


class Quality(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(FIXTURE, encoding="utf-8") as f:
            cls.fx = json.load(f)
        cls.all = rows(cls.fx)

    def test_t2_noise_floor_two_independent_passes(self):
        r = cmp.compare(rows(self.fx, lambda r: r["repeat"] == 0), rows(self.fx, lambda r: r["repeat"] == 1), keys_from=self.all)
        self.assertEqual(r["businesses"], 34)
        self.assertLessEqual(r["mean_gap_points"], 2.0)          # measured 1.35
        self.assertLessEqual(r["worst_gap_points"], 5.0)         # 3.61
        self.assertGreaterEqual(r["top10_agreement"], 7)         # 8

    def test_t2_noise_floor_on_the_first_24_questions(self):
        q24 = lambda r: r["prompt"] < 24
        r = cmp.compare(rows(self.fx, lambda r: q24(r) and r["repeat"] == 0), rows(self.fx, lambda r: q24(r) and r["repeat"] == 1),
                        keys_from=rows(self.fx, q24))
        self.assertEqual(r["businesses"], 36)                    # the 5% set of those 24 questions, both rounds
        self.assertLessEqual(r["mean_gap_points"], 2.0)          # 1.47
        self.assertLessEqual(r["worst_gap_points"], 5.0)         # 4.55
        self.assertGreaterEqual(r["top10_agreement"], 7)         # 8

    def test_t3_one_round_of_24_keeps_the_picture(self):
        r = cmp.compare(self.all, rows(self.fx, lambda r: r["prompt"] < 24 and r["repeat"] == 0))
        self.assertEqual(r["businesses"], 34)
        self.assertLessEqual(r["mean_gap_points"], 1.8)          # 1.31
        self.assertLessEqual(r["worst_gap_points"], 5.0)         # 4.14
        self.assertGreaterEqual(r["top10_agreement"], 8)         # 9

    def test_t3_one_round_of_30_keeps_the_picture(self):
        r = cmp.compare(self.all, rows(self.fx, lambda r: r["repeat"] == 0))
        self.assertLessEqual(r["mean_gap_points"], 1.5)          # 0.67
        self.assertLessEqual(r["worst_gap_points"], 3.0)         # 1.81
        self.assertGreaterEqual(r["top10_agreement"], 8)         # 10

    def test_t4_the_gemini_bar(self):
        """Without any Gemini answer (a stand-in for a memory Gemini that adds nothing): the bar a real memory-mode Gemini
        comparison run must beat. Pinned so nobody moves it by accident; not asserted against a live run."""
        r = cmp.compare(self.all, rows(self.fx, lambda r: r["engine"] != "gemini"))
        self.assertAlmostEqual(r["mean_gap_points"], 2.2, delta=0.1)       # 2.17
        self.assertAlmostEqual(r["worst_gap_points"], 8.9, delta=0.1)      # 8.95
        self.assertEqual(r["top10_agreement"], 7)
        self.assertEqual(r["counted_answers"]["candidate"], {"claude": 46, "openai": 60})      # OpenAI + Claude, 30 x 2

    def test_the_fixture_has_no_names_urls_or_ids_of_the_order(self):
        text = open(FIXTURE, encoding="utf-8").read()
        self.assertNotRegex(text, r"https?://|www\.|@|ORD-\d|sk-[A-Za-z0-9]|\.com\b")
        named = {b for r in self.fx["records"] for b in r["named"]}
        self.assertTrue(all(re.fullmatch(r"biz-\d{3}", b) for b in named))
        self.assertEqual(self.fx["target"], "target (never named)")


if __name__ == "__main__":
    unittest.main()
