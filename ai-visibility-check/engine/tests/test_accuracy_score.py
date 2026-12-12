"""R1 accuracy audit, part 1: counts, Gemini never counted, re-ask selection, the three re-ask rules, the correction list and
the Appendix A.12 headline texts. Offline."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from test_accuracy_plan import NoNetworkMixin, make
from aivis.accuracy import matcher as M
from aivis.accuracy import score as S
from aivis.accuracy import texts

ISO = "2026-12-12T11:18:00+02:00"
DATE = "12 Dec 2026"


def cell(status, q="x"):
    return M.Cell(status, q if status != M.NOT_STATED else "", "", q)


def res(engine, fact, status, cites=(), qid="q1"):
    return S.Result(engine, fact, cell(status), qid, "", list(cites))


class Counts(NoNetworkMixin, unittest.TestCase):
    def test_counted_engines_only_and_gemini_never(self):
        r = {}
        for i, st in enumerate([M.RIGHT] * 5 + [M.DIFFERS] * 2 + [M.NOT_STATED] * 3 + [M.COULD_NOT_TELL]):
            r[("openai", f"f{i}")] = res("openai", f"f{i}", st)
        for i, st in enumerate([M.RIGHT, M.RIGHT, M.DIFFERS, M.NOT_STATED]):
            r[("claude", f"f{i}")] = res("claude", f"f{i}", st)
        c1 = S.count_results(r)
        self.assertEqual(c1, {"R": 7, "D": 3, "N": 4, "T": 1, "C": 15})
        for i in range(30):
            r[("gemini", f"f{i}")] = res("gemini", f"f{i}", [M.DIFFERS, M.RIGHT, M.NOT_STATED, M.COULD_NOT_TELL][i % 4])
        self.assertEqual(S.count_results(r), c1)

    def test_only_gemini_differs_gives_d_zero_and_no_list(self):
        f = make()
        r = {("openai", "phone"): res("openai", "phone", M.RIGHT), ("claude", "phone"): res("claude", "phone", M.RIGHT),
             ("gemini", "phone"): res("gemini", "phone", M.DIFFERS, ["https://www.example.com/x"])}
        self.assertEqual(S.count_results(r)["D"], 0)
        self.assertEqual(S.correction_list(f, r), [])


class Headline(NoNetworkMixin, unittest.TestCase):
    def test_normal(self):
        c = {"R": 20, "D": 3, "N": 2, "T": 1, "C": 26}
        self.assertEqual(texts.headline(c, ISO), [f"20 right, 3 differ, 2 not stated, 1 could not be checked, across 26 checks on {DATE}."])

    def test_d_zero(self):
        c = {"R": 24, "D": 0, "N": 1, "T": 1, "C": 26}
        self.assertEqual(texts.headline(c, ISO), [
            f"24 right, 0 differ, 1 not stated, 1 could not be checked, across 26 checks on {DATE}.",
            "No assistant gave an answer that differs from what you typed. 24 of 26 checks were Right; 1 were not stated and 1 "
            f"could not be checked. This is a dated record of what the assistants said on {DATE}, not a promise about later answers."])

    def test_not_a_clean_result(self):
        c = {"R": 12, "D": 0, "N": 9, "T": 5, "C": 26}
        self.assertEqual(texts.headline(c, ISO)[1], "No answer differed from what you typed, but 14 of 26 checks could not be "
                         "confirmed (not stated or could not be checked). That is not a clean result.")

    def test_a_third_is_not_more_than_a_third(self):
        c = {"R": 16, "D": 0, "N": 8, "T": 0, "C": 24}      # N+T = C/3 exactly: the clean text
        self.assertTrue(texts.headline(c, ISO)[1].startswith("No assistant gave an answer"))
        c = {"R": 15, "D": 0, "N": 9, "T": 0, "C": 24}
        self.assertTrue(texts.headline(c, ISO)[1].startswith("No answer differed"))

    def test_time_is_the_stored_ask_time(self):
        self.assertEqual(texts.ask_time_text(ISO), "12 Dec 2026, 11:18 UTC+02:00")
        self.assertIn("on 12 Dec 2026, 11:18 UTC+02:00. They are AI-generated", texts.notice(ISO))

    def test_notice_is_the_appendix_text(self):
        self.assertTrue(texts.notice(ISO).startswith("What you are looking at: your report compares what each AI assistant said "
                                                     "with the facts you typed. 'Differs' means the answer differs from what you typed."))
        self.assertTrue(texts.notice(ISO).endswith("Factual statements in AI answers should not be relied on without checking them."))


class Reasks(NoNetworkMixin, unittest.TestCase):
    @staticmethod
    def unit(n_differs, filler=1):
        d = {f"a{i}": cell(M.DIFFERS) for i in range(n_differs)}
        d.update({f"b{i}": cell(M.RIGHT) for i in range(filler)})
        return d

    def test_selection_rules(self):
        cells = {("openai", "q1"): self.unit(1), ("openai", "q2"): self.unit(3), ("claude", "q2"): self.unit(3),
                 ("claude", "q4"): self.unit(0), ("gemini", "q2"): self.unit(7), ("claude", "q1"): self.unit(2)}
        sure = {k: True for k in cells}
        self.assertEqual(S.select_reasks(cells, sure), [("openai", "q2"), ("claude", "q2"), ("claude", "q1"), ("openai", "q1")])
        self.assertNotIn(("gemini", "q2"), S.select_reasks(cells, sure))
        sure[("claude", "q2")] = False
        self.assertNotIn(("claude", "q2"), S.select_reasks(cells, sure))
        self.assertEqual(S.select_reasks(cells, {k: True for k in cells}), S.select_reasks(dict(reversed(list(cells.items()))), {k: True for k in cells}))

    def test_at_most_six(self):
        cells = {(e, q): self.unit(1) for e in S.COUNTED for q in ("q1", "q2", "q3", "q4")}
        self.assertEqual(len(S.select_reasks(cells, {k: True for k in cells})), 6)
        self.assertEqual(len(S.select_reasks(cells, {k: True for k in cells}, limit=2)), 2)

    def test_three_result_rules(self):
        d1, d2, right = cell(M.DIFFERS, "8-5"), cell(M.DIFFERS, "8:00-17:00"), cell(M.RIGHT, "9-5")
        c, conf = S.resolve_pair(d1, d2)
        self.assertEqual((c.status, c.note, conf), (M.DIFFERS, "Differs (confirmed)", "confirmed"))
        c, conf = S.resolve_pair(d1, right)
        self.assertEqual((c.status, conf), (M.COULD_NOT_TELL, "answers_changed"))
        self.assertIn("8-5", c.quote)
        self.assertIn("9-5", c.quote)
        c, conf = S.resolve_pair(d1, None)
        self.assertEqual((c.status, c.note, conf), (M.DIFFERS, "Differs (asked once)", "asked_once"))
        c, conf = S.resolve_pair(right, d1)
        self.assertEqual((c.status, conf), (M.RIGHT, ""))


class CorrectionList(NoNetworkMixin, unittest.TestCase):
    def test_order_rule(self):
        f = make()
        r = {}
        # phone: Differs on one engine, no page; address: both engines, no page; hours_mon: one engine, citing;
        # hours_tue: two engines, one citing (so it beats hours_mon on the second key); website: Gemini only (ignored)
        for e in S.COUNTED:
            for fact in ("phone", "address", "hours_mon", "hours_tue", "website"):
                r[(e, fact)] = res(e, fact, M.RIGHT)
        r[("openai", "phone")] = res("openai", "phone", M.DIFFERS)
        r[("openai", "address")] = res("openai", "address", M.DIFFERS)
        r[("claude", "address")] = res("claude", "address", M.DIFFERS)
        r[("claude", "hours_mon")] = res("claude", "hours_mon", M.DIFFERS, ["https://www.example.com/p"])
        r[("openai", "hours_tue")] = res("openai", "hours_tue", M.DIFFERS, ["https://www.example.com/q"])
        r[("claude", "hours_tue")] = res("claude", "hours_tue", M.DIFFERS)
        r[("gemini", "website")] = res("gemini", "website", M.DIFFERS, ["https://www.example.com/g"])
        out = S.correction_list(f, r)
        self.assertEqual([x["fact"] for x in out], ["hours_tue", "hours_mon", "address", "phone"])
        self.assertEqual([x["citing"] for x in out], [1, 1, 0, 0])      # equal citing: more counted engines first
        self.assertEqual(out[0]["engines"], ["openai", "claude"])
        self.assertEqual(out[1]["pages"], ["https://www.example.com/p"])
        self.assertEqual(out[0]["text"], "Correct this on: Google Business Profile")
        self.assertEqual([n for n, _ in out[0]["links"]], ["Bing Places for Business", "Apple Business Connect", "Yelp for Business", "your own website"])

    def test_gemini_cannot_reorder(self):
        f = make()
        base = {("openai", "phone"): res("openai", "phone", M.DIFFERS), ("claude", "address"): res("claude", "address", M.DIFFERS)}
        with_g = dict(base)
        with_g[("gemini", "address")] = res("gemini", "address", M.DIFFERS, ["https://www.example.com/g"])
        with_g[("gemini", "phone")] = res("gemini", "phone", M.DIFFERS, ["https://www.example.com/g"])
        self.assertEqual(S.correction_list(f, base), S.correction_list(f, with_g))

    def test_title_and_beta_line(self):
        self.assertEqual(texts.CORRECT_IT_TITLE, "Where to correct it")
        self.assertIn("beta", texts.CHATGPT_BETA_LINE)
        self.assertIn("if ChatGPT already lists your business", texts.CHATGPT_BETA_LINE)

    def test_gemini_text(self):
        self.assertEqual(texts.GEMINI_HEADER, "Gemini (API, no web search)")
        self.assertEqual(texts.GEMINI_NOTE, "Gemini answered from the model's own knowledge, without web search, and is not counted "
                         "in the score. The Gemini app can read Google Maps; this test did not.")
        self.assertEqual(texts.STATUS_LABELS["DIFFERS"], "Differs")
        self.assertNotIn("Different", " ".join(texts.STATUS_LABELS.values()))


if __name__ == "__main__":
    unittest.main()
