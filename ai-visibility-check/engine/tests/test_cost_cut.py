"""CR-AVC-COST-CUT part 1 (COST-1): AIVIS_ROUNDS, AIVIS_PROMPTS, the measured price table, the method sentence, the hold.
Fake providers priced from the measured table and the stored baseline only: no paid call, no network."""
import contextlib
import json
import os
import sys
import tempfile
import unittest
import urllib.request
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from aivis import config, jobs, report_parts
from aivis import compare as cmp
from aivis.__main__ import main as cli_main
from aivis.niches import get_niche
from aivis.order import (OrderError, OrderHeld, estimate_cost, is_adaptive, run_order, select_confirmations, tier)
from aivis.prompts import generate_prompts
from aivis.providers import BudgetGuard
from aivis.providers.base import Answer
from aivis.report import to_markdown
from aivis.report_pro import render
from test_cost_control import CITY, NICHE, ROSTER, FakeEngine, _order

FIXTURE = os.path.join(HERE, "fixtures", "golden", "raleigh-paid-180-anon.json")
ENGINES = config.PAID_ENGINES
PER = {"openai": 0.0751, "gemini": 0.1217, "claude": 0.0511}
PER_MEMORY = {**PER, "gemini": 0.0183}                # Gemini without Google Search (its own CR); the other two as measured
MEMORY = {"AIVIS_COST_GEMINI": "0.0183"}             # the Gemini memory price (the mode itself is another CR's switch)
RECOMMENDED = {**MEMORY, "AIVIS_ROUNDS": "adaptive", "AIVIS_PROMPTS": "24", "AIVIS_ORDER_CAP_USD": "6"}
SWITCHES = ("AIVIS_ROUNDS", "AIVIS_PROMPTS", "AIVIS_CONFIRM_MAX", "AIVIS_ORDER_CAP_USD", "AIVIS_HOLD_RATIO",
            "AIVIS_GEMINI_MODE", "AIVIS_COST_GEMINI", "AIVIS_COST_OPENAI", "AIVIS_COST_CLAUDE")


@contextlib.contextmanager
def env(**kw):
    with mock.patch.dict(os.environ):
        for k in SWITCHES:
            os.environ.pop(k, None)
        os.environ.update({k: str(v) for k, v in kw.items()})
        yield


class NamingEngine(FakeEngine):
    """A fake engine whose answer names the customer (DrainMaster) for the question numbers in `named`, and is blank for
    those in `blank`. The cost of one call is the measured table (or `real`)."""
    def __init__(self, name, guard, prompts, named=(), blank=(), price=PER_MEMORY, scale=1.0, **kw):
        real = (lambda n: price[name] * scale(n)) if callable(scale) else price[name] * scale
        super().__init__(name, guard, est=price[name], real=real, **kw)
        self.index = {p.text: i for i, p in enumerate(prompts)}
        self.named, self.blank = set(named), set(blank)

    def ask(self, prompt, city="", run=0):
        ans = super().ask(prompt, city, run)
        i = self.index[prompt]
        ans.text = "" if i in self.blank else ("1. DrainMaster\n2. Alpha Plumbing" if i in self.named else "1. Alpha Plumbing\n2. Beta Rooter")
        return ans


def questions(n):
    return generate_prompts(get_niche(NICHE), CITY, n, 0)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def engines(self, named_by=None, n=24, blank_by=None, scale=1.0, guard=None, price=PER_MEMORY):
        g = guard or BudgetGuard(50)
        qs = questions(n)
        named_by, blank_by = named_by or {}, blank_by or {}
        return [NamingEngine(e, g, qs, named_by.get(e, ()), blank_by.get(e, ()), price=price, scale=scale) for e in ENGINES]

    def go(self, engines, oid="X-1", **kw):
        order = _order(oid, engines=ENGINES)
        return run_order(order, mode="paid", out_dir=self.tmp.name, providers=engines, roster=ROSTER,
                         purpose="customer_order", render=lambda res, **k: render(res, sample=False, **k), **kw)

    def read(self, oid, name):
        with open(os.path.join(self.tmp.name, oid, name), encoding="utf-8") as f:
            return json.load(f)


def calls(es):
    return sum(len(e.calls) for e in es)


# ------------------------------------------------------------------------------------------------ T1 prices and switches
class Prices(unittest.TestCase):
    def test_measured_table_and_default_projection(self):
        with env():
            self.assertEqual(config.PAID_COST_PER_CALL, PER)
            self.assertAlmostEqual(config.project_cost(ENGINES, 30, 2), 14.87, delta=0.05)
            self.assertAlmostEqual(estimate_cost(_order("P", engines=ENGINES)), 14.87, delta=0.05)

    def test_candidate_model_rates_are_data_only(self):
        want = {("openai", "gpt-6.1-terra"): (1.00, 5.00), ("openai", "gpt-6-luna"): (0.10, 0.50),
                ("claude", "claude-haiku-5-5"): (0.10, 0.50), ("gemini", "gemini-3.5-flash-lite"): (0.30, 2.50)}
        for k, (i, o) in want.items():
            r = config.rates_for(*k)
            self.assertEqual((r["in"], r["out"]), (i, o), k)
            self.assertNotEqual(config.DEFAULT_MODELS[k[0]], k[1])          # nothing selects them by default
        from aicore import client as ai
        self.assertFalse(ai.is_priced("gemini", "gemini-3.8-flash"))      # not added on purpose (price doubles 1 Jan 2027)
        self.assertEqual(config.DEFAULT_MODELS, {"openai": "gpt-6.2-sol", "gemini": "gemini-4-hydrogen", "claude": "claude-sonnet-5-5", "muse": "muse-spark-1.3"})

    def test_switch_values(self):
        with env():
            self.assertEqual((config.rounds_mode(), config.prompts_count(), config.confirm_max()), ("full", 30, 8))
        for raw, want in (("20", 20), ("24", 24), ("30", 30), ("19", 30), ("31", 30), ("x", 30), ("", 30), ("24.5", 30)):
            with env(AIVIS_PROMPTS=raw):
                self.assertEqual(config.prompts_count(), want, raw)
        for raw, want in (("0", 0), ("8", 8), ("30", 30), ("31", 8), ("-1", 8), ("a", 8)):
            with env(AIVIS_CONFIRM_MAX=raw):
                self.assertEqual(config.confirm_max(), want, raw)
        with env(AIVIS_ROUNDS="Adaptive"):
            self.assertEqual(config.rounds_mode(), "adaptive")
        with env(AIVIS_ROUNDS="twice"), self.assertRaises(ValueError):
            config.rounds_mode()

    def test_a_bad_rounds_value_stops_an_order_before_any_call(self):
        with env(AIVIS_ROUNDS="twice"), tempfile.TemporaryDirectory() as d:
            es = [FakeEngine(e, BudgetGuard(50)) for e in ENGINES]
            with self.assertRaises(OrderError):
                run_order(_order("B", engines=ENGINES), mode="paid", out_dir=d, providers=es, purpose="customer_order")
            self.assertEqual(calls(es), 0)

    def test_tiers(self):
        o = _order("T", engines=ENGINES)
        with env():
            self.assertEqual(tier(o), (30, 2))
        with env(AIVIS_ROUNDS="single"):
            self.assertEqual(tier(o), (30, 1))
        with env(AIVIS_ROUNDS="adaptive", AIVIS_PROMPTS="24"):
            self.assertEqual(tier(o), (24, 1))
            self.assertTrue(is_adaptive(o))
            self.assertEqual(tier(_order("T", plan="lean", engines=ENGINES)), (20, 1))      # lean is never changed
            self.assertFalse(is_adaptive(_order("T", plan="lean", engines=ENGINES)))

    def test_the_smaller_question_set_is_the_first_n_of_the_30(self):
        for niche, city in ((NICHE, CITY), ("dentist", "Raleigh, NC")):
            full = [p.text for p in generate_prompts(get_niche(niche), city, 30, 0)]
            for n in range(20, 30):
                self.assertEqual([p.text for p in generate_prompts(get_niche(niche), city, n, 0)], full[:n], (niche, n))

    def test_fixture_questions_are_the_prefix_of_the_generator(self):
        with open(FIXTURE) as f:
            fx = json.load(f)
        got = [p.text for p in generate_prompts(get_niche("dentist"), "Raleigh, NC", 30, 0)]
        self.assertEqual([p["text"] for p in fx["prompts"]], got)
        self.assertEqual(got[:24], [p.text for p in generate_prompts(get_niche("dentist"), "Raleigh, NC", 24, 0)])


# ------------------------------------------------------------------------------------------------ T6 the hold
class Hold(Base):
    def test_a_six_dollar_cap_holds_the_defaults_with_zero_calls_and_spend(self):
        g = BudgetGuard(6)
        es = [FakeEngine(e, g, est=PER[e], real=PER[e]) for e in ENGINES]
        with env(AIVIS_ORDER_CAP_USD="6"), self.assertRaises(OrderHeld) as cm:
            self.go(es)
        self.assertEqual((calls(es), g.spent), (0, 0.0))
        self.assertAlmostEqual(cm.exception.projected, 14.87, delta=0.05)

    def test_hold_line_is_cap_times_ratio(self):
        with env(AIVIS_ORDER_CAP_USD="6", AIVIS_HOLD_RATIO="0.85"):
            self.assertAlmostEqual(config.hold_at(config.order_cap_usd()), 5.10, places=4)

    def test_recommended_settings_project_and_run(self):
        with env(**RECOMMENDED):
            o = _order("R", engines=ENGINES)
            self.assertEqual(tier(o), (24, 1))
            self.assertAlmostEqual(config.project_cost(ENGINES, 24, 1), 3.47, delta=0.05)           # round 1: 72 calls
            self.assertAlmostEqual(estimate_cost(o), 4.07, delta=0.05)                              # + 8 at the dearest engine
            _, log = self.go(self.engines())
            self.assertAlmostEqual(log["projected_usd"], 4.07, delta=0.05)
            self.assertLessEqual(log["projected_usd"], 5.00)

    def test_the_same_recommended_cap_with_the_switches_unset_holds(self):
        with env(AIVIS_ORDER_CAP_USD="6", **MEMORY), self.assertRaises(OrderHeld):
            self.go(self.engines(n=30))
        with env(AIVIS_ORDER_CAP_USD="6", AIVIS_ROUNDS="adaptive", **MEMORY):       # 30 questions: 4.33 + 0.60 = 4.94 (information)
            self.assertAlmostEqual(config.project_cost(ENGINES, 30, 1), 4.33, delta=0.05)
            self.assertAlmostEqual(estimate_cost(_order("R", engines=ENGINES)), 4.94, delta=0.05)


# ------------------------------------------------------------------------------------------------ run tests, fake providers
class Runs(Base):
    def test_never_named_makes_72_calls_and_no_confirmation(self):
        with env(**RECOMMENDED):
            es = self.engines()
            res, log = self.go(es)
        self.assertEqual(calls(es), 72)
        self.assertAlmostEqual(log["spent_usd"], 3.47, delta=0.05)
        self.assertEqual((log["rounds"], log["round1_calls"], log["confirm_calls"], log["confirm_max"]), ("adaptive", 72, 0, 8))
        self.assertNotIn("confirm_skipped", log)
        self.assertEqual(log["expected"], 72 // 3)
        self.assertIsNone(res.confirmation)

    def test_named_in_40_answers_asks_8_again_round_robin(self):
        named = {"openai": range(0, 14), "gemini": range(0, 14), "claude": range(0, 12)}     # 14 + 14 + 12 = 40 of 72
        with env(**RECOMMENDED):
            es = self.engines(named)
            res, log = self.go(es)
        self.assertEqual([len(e.calls) for e in es], [24 + 3, 24 + 3, 24 + 2])
        self.assertEqual(calls(es), 80)
        self.assertEqual(log["confirm_calls"], 8)
        self.assertAlmostEqual(log["spent_usd"], 3.85, delta=0.05)
        self.assertLessEqual(log["spent_usd"], log["projected_usd"] + 1e-6)
        for e in es:                                                     # the re-asks are the first named questions, repeat 1
            self.assertEqual([c for c in e.calls if c[1] == 1], [(q.text, 1) for q in questions(24)[:len(e.calls) - 24]])
        s = res.score                                                    # the headline is round 1 only
        self.assertEqual(s.total_answers, 72)
        self.assertEqual(sum(p.target_hits for p in s.providers), 40)
        self.assertEqual(len(res.records), 72)
        self.assertEqual(res.confirmation, {"asked": 8, "named": 8})
        ans = self.read("X-1", "answers.json")
        self.assertEqual(len(ans), 80)
        self.assertEqual(sum(1 for a in ans if a.get("round") == 2), 8)
        self.assertEqual(log["usage"]["total"]["calls"], 80)
        self.assertEqual(log["expected"], 24)                            # per engine, round 1 only

    def test_named_in_3_answers_asks_3_again(self):
        with env(**RECOMMENDED):
            es = self.engines({"openai": [2], "gemini": [5], "claude": [7]})
            _, log = self.go(es)
        self.assertEqual(calls(es), 75)
        self.assertEqual(log["confirm_calls"], 3)

    def test_blanks_are_never_asked_again(self):
        with env(**RECOMMENDED):
            es = self.engines({"openai": range(24)}, blank_by={"openai": [3, 4, 5]})
            _, log = self.go(es)
        again = [c for c in es[0].calls if c[1] == 1]
        self.assertEqual(len(again), 8)
        self.assertEqual([c[0] for c in again], [q.text for i, q in enumerate(questions(24)) if i not in (3, 4, 5)][:8])
        blanks = {q.text for q in questions(24)[3:6]}
        self.assertTrue(blanks.isdisjoint({c[0] for c in again}))
        self.assertEqual(log["blank_by_engine"]["openai"]["blank"], 3)

    def test_confirm_max_is_the_ceiling_and_zero_turns_it_off(self):
        named = {e: range(24) for e in ENGINES}
        with env(AIVIS_CONFIRM_MAX="3", **RECOMMENDED):
            es = self.engines(named)
            self.go(es)
            self.assertEqual(calls(es), 75)
        with env(AIVIS_CONFIRM_MAX="0", **RECOMMENDED):
            es = self.engines(named)
            _, log = self.go(es, "X-2")
            self.assertEqual(calls(es), 72)
            self.assertEqual(log["confirm_calls"], 0)

    def test_confirm_skipped_hold_when_round_1_cost_more_than_projected(self):
        named = {e: range(24) for e in ENGINES}
        with env(AIVIS_ORDER_CAP_USD="5.6", AIVIS_HOLD_RATIO="0.85", **{k: v for k, v in RECOMMENDED.items() if k != "AIVIS_ORDER_CAP_USD"}):
            # hold line 4.76: the gate passes at 4.07 projected; round 1 really cost 1.3x = 4.51, and 4.51 + 0.60 is over it
            es = self.engines(named, scale=lambda n: 1.0 if n == 0 else 1.3, guard=BudgetGuard(5.6))   # dearer after the pilot
            res, log = self.go(es)
        self.assertEqual(calls(es), 72)
        self.assertEqual(log["confirm_skipped"], "hold")
        self.assertEqual(log["confirm_calls"], 0)
        self.assertEqual(len(res.records), 72)

    def test_a_run_held_at_the_start_is_orderheld_not_confirm_skipped(self):
        with env(AIVIS_ORDER_CAP_USD="4", **{k: v for k, v in RECOMMENDED.items() if k != "AIVIS_ORDER_CAP_USD"}), \
                self.assertRaises(OrderHeld):
            self.go(self.engines())

    def test_the_answer_share_rule_uses_round_1(self):
        with env(**RECOMMENDED):
            es = self.engines({"openai": range(24)}, blank_by={"claude": [3, 4]})
            res, log = self.go(es)                                       # 22 of 24 answered: over 80%
        self.assertEqual(log["expected"], 24)
        self.assertEqual(len(res.records), 72)

    def test_stored_confirmations_are_not_paid_twice(self):
        named = {e: range(24) for e in ENGINES}
        with env(**RECOMMENDED):
            first = self.engines(named)
            self.go(first)
            second = self.engines(named)
            _, log = self.go(second)
        self.assertEqual(calls(second), 0)
        self.assertEqual(log["confirm_calls"], 0)

    def test_single_makes_one_round_and_no_reasks(self):
        with env(AIVIS_ROUNDS="single", **MEMORY):
            es = self.engines(n=30)
            _, log = self.go(es, cap_usd=50)
        self.assertEqual(calls(es), 90)
        self.assertNotIn("confirm_calls", log)

    def test_defaults_make_180_calls_and_leave_the_report_alone(self):
        with env():
            es = self.engines(n=30, price=PER)
            res, log = self.go(es, cap_usd=18)
            self.assertEqual(calls(es), 180)
            self.assertAlmostEqual(log["spent_usd"], 14.87, delta=0.05)
            self.assertIsNone(res.run_info)
            self.assertIsNone(res.confirmation)
            with open(os.path.join(self.tmp.name, "X-1", "report.html"), encoding="utf-8") as f:
                html = f.read()
        for text in ("This report used", "Asked again where you were named"):
            self.assertNotIn(text, html)


# ------------------------------------------------------------------------------------------------ T5 the pure selection
def load_fixture():
    with open(FIXTURE) as f:
        return json.load(f)


class FakeMention:
    def __init__(self, hit):
        self.hit = hit


class Selection(unittest.TestCase):
    def setUp(self):
        self.fx = load_fixture()
        self.round1 = [r for r in self.fx["records"] if r["repeat"] == 0]
        self.prompts = [p["text"] for p in self.fx["prompts"]]

    def records(self, biz):
        out = []
        for r in self.round1:
            ans = Answer(r["engine"], r["model"], self.prompts[r["prompt"]], "" if r["blank"] else "text", [], "web-search", 0.0, 0, {})
            out.append((ans, [biz in r["named"]] if not r["blank"] else [], "best"))
        return out

    def test_every_business_of_the_fixture_as_the_customer(self):
        bizs = cmp.businesses(cmp._rows(self.fx))
        self.assertEqual(len(bizs), 34)
        for biz in bizs:
            recs = self.records(biz)
            named = sum(1 for r in self.round1 if biz in r["named"] and not r["blank"])
            got = select_confirmations(recs, lambda ms: any(ms), 8)
            again = select_confirmations(recs, lambda ms: any(ms), 8)
            self.assertEqual(got, again)                                           # deterministic
            self.assertEqual(len(got), min(named, 8), biz)
            blank = {(r["engine"], self.prompts[r["prompt"]]) for r in self.round1 if r["blank"]}
            self.assertTrue(all((e, t) not in blank for e, t, _ in got))           # never a blank
            self.assertEqual(len({(e, t) for e, t, _ in got}), len(got))
            # round-robin: while an engine still has named questions, no engine is 2 ahead of another that does
            avail = {e: sum(1 for r in self.round1 if r["engine"] == e and biz in r["named"] and not r["blank"]) for e in ("openai", "gemini", "claude")}
            seen = {}
            for e, _, _ in got:
                seen[e] = seen.get(e, 0) + 1
                for o in avail:
                    if o != e and avail[o] >= seen[e]:
                        self.assertGreaterEqual(seen.get(o, 0), seen[e] - 1, (biz, e, o))
            denom = sum(1 for r in self.round1 if not r["blank"])
            head = sum(1 for r in self.round1 if biz in r["named"] and not r["blank"]) / denom     # the headline: round 1 only
            self.assertAlmostEqual(named / denom, head, places=4)

    def test_round_robin_split_and_cap(self):
        mk = lambda e, i: (Answer(e, "m", f"q{i}", "t", [], "web-search", 0.0, 0, {}), [True], "best")
        recs = [mk(e, i) for i in range(5) for e in ("openai", "gemini", "claude")]
        got = select_confirmations(recs, bool, 8)
        self.assertEqual([g[0] for g in got], ["openai", "gemini", "claude"] * 2 + ["openai", "gemini"])
        self.assertEqual([g[1] for g in got], ["q0"] * 3 + ["q1"] * 3 + ["q2"] * 2)
        self.assertEqual(select_confirmations(recs, bool, 0), [])
        self.assertEqual(len(select_confirmations(recs, bool, 30)), 15)


# ------------------------------------------------------------------------------------------------ T1 replay cost
class Replay(unittest.TestCase):
    def setUp(self):
        self.fx = load_fixture()

    def test_pins_and_total_within_a_cent(self):
        pins = self.fx["pins"]
        self.assertEqual((pins["calls"], pins["blank_answers"], pins["answers_counted"], pins["distinct_named"]), (180, 14, 166, 162))
        tot, by = 0.0, {}
        for r in self.fx["records"]:
            u = r["usage"]
            c = config.usage_cost(r["engine"], u["input_tokens"], u["output_tokens"], u["searches"], r["model"])
            by[r["engine"]] = by.get(r["engine"], 0.0) + c
            tot += c
        self.assertAlmostEqual(tot, pins["total_cost_usd"], delta=0.01)
        for e, v in pins["cost_by_engine_usd"].items():
            self.assertAlmostEqual(by[e], v, delta=0.01, msg=e)

    def test_designs_from_the_per_call_averages(self):
        avg = {}
        for e in ENGINES:
            rs = [r["usage"] for r in self.fx["records"] if r["engine"] == e]
            avg[e] = sum(config.usage_cost(e, u["input_tokens"], u["output_tokens"], u["searches"], config.DEFAULT_MODELS[e]) for u in rs) / len(rs)
        grounded, memory = sum(avg.values()), avg["openai"] + 0.0183 + avg["claude"]
        self.assertAlmostEqual(60 * grounded, 14.87, delta=0.05)               # full, grounded
        self.assertAlmostEqual(30 * grounded, 7.44, delta=0.05)                # single, grounded
        self.assertAlmostEqual(60 * memory, 8.67, delta=0.05)                  # full, memory
        self.assertAlmostEqual(24 * memory, 3.47, delta=0.05)                  # single, memory, 24 questions


# ------------------------------------------------------------------------------------------------ method sentence
class Method(Base):
    def test_sentence_text(self):
        res = mock.Mock(run_info={"questions": 24, "rounds": 1, "reasks": 8})
        self.assertEqual(report_parts.method_sentence(res, "2026-12-08"),
                         "This report used 24 questions in 1 round per assistant, plus 8 re-asks where you were named; "
                         "answers collected on 2026-12-08.")
        res.run_info = {"questions": 24, "rounds": 1, "reasks": 0}
        self.assertEqual(report_parts.method_sentence(res, "2026-12-08"),
                         "This report used 24 questions in 1 round per assistant; answers collected on 2026-12-08.")
        res.run_info = {"questions": 24, "rounds": 2, "reasks": 0}
        self.assertIn("in 2 rounds per assistant;", report_parts.method_sentence(res, "d"))
        res.run_info = None
        self.assertEqual(report_parts.method_sentence(res, "d"), "")

    def test_report_has_the_sentence_and_the_reask_line_only_when_the_run_differs(self):
        named = {e: range(24) for e in ENGINES}
        with env(**RECOMMENDED):
            res, log = self.go(self.engines(named), cap_usd=6)
        html = render(res, sample=False, date="2026-12-08")
        self.assertIn("This report used 24 questions in 1 round per assistant, plus 8 re-asks where you were named; "
                      "answers collected on 2026-12-08.", html)
        self.assertIn("Asked again where you were named: named again in 8 of 8.", html)
        self.assertIn("Asked again where you were named", to_markdown(res))
        self.assertIn("1 round per assistant", to_markdown(res))
        with env(**{**RECOMMENDED, "AIVIS_CONFIRM_MAX": "0"}):
            res0, _ = self.go(self.engines(), "X-9", cap_usd=6)
        h0 = render(res0, sample=False, date="2026-12-08")
        self.assertIn("This report used 24 questions in 1 round per assistant; answers collected on 2026-12-08.", h0)
        self.assertNotIn("plus 0", h0)
        self.assertNotIn("Asked again", h0)

    def test_no_fixed_30_or_2_repeats_printed_by_the_engine(self):
        src = os.path.join(HERE, "..", "aivis")
        for name in ("report_parts.py", "compare.py"):
            with open(os.path.join(src, name), encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn("2 repeats", text)
        self.assertNotIn("30 questions", open(os.path.join(src, "report_pro.py"), encoding="utf-8").read())


# ------------------------------------------------------------------------------------------------ compare tool + no network
class CompareTool(unittest.TestCase):
    def test_cli_prints_and_exits_0(self):
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli_main(["compare", "--baseline", FIXTURE, "--candidate", FIXTURE])
        text = out.getvalue()
        self.assertIn("mean absolute difference in share: 0.00 points", text)
        self.assertIn("top-10 agreement: 10 of 10", text)
        self.assertIn("counted answers, baseline: claude 46, gemini 60, openai 60", text)

    def test_answers_json_format_is_read(self):
        data = [{"provider": "openai", "prompt": "q", "repeat": 0, "text": "x", "mentions": [["A Dental", 1, "A Dental"]]},
                {"provider": "openai", "prompt": "q", "repeat": 1, "text": "", "mentions": []}]
        r = cmp.compare(data, data)
        self.assertEqual(r["counted_answers"]["baseline"], {"openai": 1})
        self.assertEqual(r["businesses"], 1)

    def test_ties_in_the_top_10_are_ranked_by_id(self):
        rows = [("e", "q", 0, frozenset(f"b{i:02d}" for i in range(12)))]
        r = cmp.compare(rows, [("e", "q", 0, frozenset(f"b{i:02d}" for i in range(2, 12)))])
        self.assertEqual((r["businesses"], r["top10_agreement"]), (12, 8))


class NoNetwork(Base):
    def test_a_full_adaptive_run_opens_no_url(self):
        with env(**RECOMMENDED), mock.patch.object(urllib.request, "urlopen", side_effect=AssertionError("network")):
            self.go(self.engines({e: range(24) for e in ENGINES}))


class JobsHold(unittest.TestCase):
    def test_hold_message_counts_the_allowance(self):
        with env(AIVIS_ORDER_CAP_USD="4.5", AIVIS_ROUNDS="adaptive", AIVIS_PROMPTS="24", **MEMORY):
            d = {"order_id": "J-1", "business_name": "DrainMaster", "city": CITY, "niche": NICHE, "plan": "check",
                 "engines": list(ENGINES), "paid": True}
            self.assertIn("held:", jobs.hold_message(d, 4.5))        # 4.07 > 0.85 x 4.5
            self.assertEqual(jobs.hold_message(d, 6.0), "")


if __name__ == "__main__":
    unittest.main()
