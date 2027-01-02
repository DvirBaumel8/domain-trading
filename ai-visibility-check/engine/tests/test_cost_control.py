"""AVC cost control (CR-avc-cost-control-2026-12-04): the five guarantees. No engine call, no socket: fake engines that
share a BudgetGuard like the paid providers do, or the `fake_apis` opener patched into urllib.

1 hard cap before the call   2 pilot first   3 measured prices   4 stored-answer reuse   5 dry-run pilot
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.request
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

import fake_apis
from aivis import config, jobs, signals
from aivis.__main__ import main as cli_main
from aivis.audit import result_from_saved, run_audit
from aivis.niches import get_niche
from aivis.order import (AnswerShortfall, Order, OrderError, PilotFailed, TIERS, build_providers,
                         estimate_cost, run_order)
from aivis.order import OrderHeld, FreshPaidNotApproved  # noqa: F401
from aivis.prompts import generate_prompts
from aivis.providers import REGISTRY, BudgetGuard, ProviderError
from aivis.providers.base import Answer, Provider

CITY, NICHE = "Columbus, OH", "plumber"
ROSTER = ["Alpha Plumbing", "Beta Rooter"]
KEYS = ("OPENAI_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY")


class FakeEngine(Provider):
    """Behaves like a paid provider: reserve() before the 'network', settle() after. `real` is the true cost of one
    call (float or f(call_no)); `est` is what the config would have guessed."""
    paid = True
    mode = "web-search"

    def __init__(self, name, guard, est=0.05, real=0.05, model="m1", usage="ok", fail=None, text="1. Alpha Plumbing\n2. Beta Rooter"):
        self.name, self.guard, self.est_cost_per_call, self.real, self.model = name, guard, est, real, model
        self.usage, self.fail, self.text = usage, fail or (lambda n: False), text
        self.calls = []                      # what actually reached the "network": (prompt, run)
        guard.set_estimate(name, est)

    def ask(self, prompt, city="", run=0):
        self.guard.reserve(self.name)
        n = len(self.calls)
        self.calls.append((prompt, run))
        if self.fail(n):
            raise ProviderError("down", reason="http_500")
        text = "" if self.usage == "empty" else self.text
        if self.usage == "none":
            cost = round(self.guard.projected(self.name), 6)
            u = {"input_tokens": 0, "output_tokens": 0, "searches": 0, "cost_usd": cost, "measured": False}
            self.guard.settle(self.name, cost, measured=False)
        else:
            cost = self.real(n) if callable(self.real) else self.real
            u = {"input_tokens": 1000, "output_tokens": 100, "searches": 1, "cost_usd": cost, "measured": True}
            self.guard.settle(self.name, cost, measured=True)
        return Answer(self.name, self.model, prompt, text, [], "web-search", self.est_cost_per_call, run, u)


def _order(oid, engines=("openai",), **k):
    return Order(**{**dict(order_id=oid, business_name="DrainMaster", city=CITY, niche=NICHE, plan="check",
                           paid_ref="x", paid=True, engines=list(engines)), **k})


def _first_prompt():
    return generate_prompts(get_niche(NICHE), CITY, 30, 0)[0].text


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def go(self, order, engines, cap, **kw):
        return run_order(order, mode="paid", cap_usd=cap, approved_fresh_paid=True, out_dir=self.tmp.name, providers=engines, roster=ROSTER, **kw)

    def folder(self, oid):
        return os.path.join(self.tmp.name, oid)

    def read(self, oid, name):
        with open(os.path.join(self.folder(oid), name), encoding="utf-8") as f:
            return json.load(f)


# ---------------------------------------------------------------- 1. hard cap, measured, before the call
class HardCap(Base):
    def test_stops_before_the_call_that_would_pass_the_cap(self):
        g = BudgetGuard(1.00)
        e = FakeEngine("openai", g, est=0.0125, real=0.0625)         # real cost is 5x the estimate: 60 x 0.0125 fits the hold line
        _, log = self.go(_order("C-1"), [e], 1.00, pilot=False)      # a cap stop with answers in hand is a partial result now
        self.assertEqual(len(e.calls), 16)                            # 16 x 0.0625 = 1.00; the 17th was refused BEFORE the call
        self.assertLessEqual(g.spent, 1.00 + 1e-9)
        self.assertLessEqual(log["spent_usd"], 1.00 + 1e-9)
        self.assertEqual((log["partial"]["engine"], log["partial"]["cap_usd"]), ("openai", 1.0))

    def test_stopped_and_artifacts_say_why(self):
        g = BudgetGuard(1.00)
        e = FakeEngine("openai", g, est=0.0125, real=0.0625)
        self.go(_order("C-2"), [e], 1.00, pilot=False)
        log = self.read("C-2", "order-log.json")
        st = log["stopped"]
        self.assertEqual((st["reason"], st["engine"], st["cap_usd"], st["answers_kept"]), ("spend_cap", "openai", 1.0, 16))
        self.assertAlmostEqual(st["spent_usd"], 1.0, places=6)
        self.assertAlmostEqual(st["next_call_usd"], 0.0625, places=6)
        self.assertEqual(len(self.read("C-2", "answers.json")), 16)
        self.assertAlmostEqual(log["spent_usd"], 1.0, places=4)
        self.assertFalse(os.path.exists(os.path.join(self.folder("C-2"), "report.html")))

    def test_run_audit_ends_the_whole_run_at_once(self):
        g = BudgetGuard(0.30)
        a, b = FakeEngine("openai", g, real=0.1), FakeEngine("claude", g, real=0.1)
        res = run_audit(get_niche(NICHE), CITY, "DrainMaster", ROSTER, [a, b], n_prompts=6, repeats=2)
        self.assertEqual((len(a.calls), len(b.calls)), (2, 1))        # round-robin: openai, claude, openai; the 4th call (claude) is refused
        self.assertEqual(res.stopped["engine"], "claude")
        self.assertEqual(res.stopped["answers_kept"], 3)

    def test_response_without_usage_still_counts_and_the_cap_holds(self):
        g = BudgetGuard(1.00)
        e = FakeEngine("openai", g, est=0.1, usage="none")
        res = run_audit(get_niche(NICHE), CITY, "DrainMaster", ROSTER, [e], n_prompts=30, repeats=1)
        self.assertEqual(len(e.calls), 10)                            # each unmeasured call is settled at 0.10
        self.assertLessEqual(g.spent, 1.00 + 1e-9)
        self.assertIsNotNone(res.stopped)
        self.assertFalse(res.records[0][0].usage["measured"])

    def test_real_paid_provider_without_usage_settles_at_the_engine_max(self):
        seen = []

        def opener(req, timeout=None):
            seen.append(1)
            return fake_apis._Resp(json.dumps({"output": [{"type": "message", "content": [
                {"type": "output_text", "text": "1. Alpha Plumbing", "annotations": []}]}]}).encode())
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "FAKE", "AIVIS_COST_OPENAI": "0.1"}):
            g = BudgetGuard(0.35)
            p = REGISTRY["openai"](budget=g, allow_paid=True, opener=opener)
            answers = []
            with self.assertRaises(ProviderError) as cm:
                for i in range(10):
                    answers.append(p.ask(f"q{i}"))
        self.assertEqual(len(seen), 3)                                # the 4th call never left the process
        self.assertEqual(cm.exception.reason, "spend_cap")
        self.assertTrue(cm.exception.permanent)
        self.assertAlmostEqual(g.spent, 0.3)
        self.assertEqual([a.usage["measured"] for a in answers], [False] * 3)

    def test_real_paid_provider_measures_and_uses_the_largest_call_as_projection(self):
        bodies = iter([{"input_tokens": 1000, "output_tokens": 100}, {"input_tokens": 40000, "output_tokens": 4000}])

        def opener(req, timeout=None):
            return fake_apis._Resp(json.dumps({"output": [{"type": "message", "content": [
                {"type": "output_text", "text": "x", "annotations": []}]}], "usage": next(bodies)}).encode())
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "FAKE"}):
            g = BudgetGuard(5.0)
            p = REGISTRY["openai"](budget=g, allow_paid=True, opener=opener)
            self.assertEqual(g.projected("openai"), config.PAID_COST_PER_CALL["openai"])      # nothing measured yet
            p.ask("a")
            big = p.ask("b").usage["cost_usd"]
        self.assertEqual(g.projected("openai"), big)
        self.assertTrue(g.projected("openai") > 0.06)

    def test_a_failed_call_does_not_count(self):
        def boom(req, timeout=None):
            raise OSError("down")
        with mock.patch.dict(os.environ, {"CLAUDE_X": "1", "ANTHROPIC_API_KEY": "FAKE"}):
            g = BudgetGuard(1.0)
            p = REGISTRY["claude"](budget=g, allow_paid=True, opener=boom)
            with self.assertRaises(ProviderError):
                p.ask("q")
        self.assertEqual(g.spent, 0.0)
        self.assertEqual(g.by_engine, {})

    def test_two_engines_share_one_cap(self):
        g = BudgetGuard(0.50)
        a, b = FakeEngine("openai", g, real=0.0625), FakeEngine("claude", g, real=0.1)
        res = run_audit(get_niche(NICHE), CITY, "DrainMaster", ROSTER, [a, b], n_prompts=6, repeats=1)
        self.assertEqual((len(a.calls), len(b.calls)), (3, 3))        # round-robin: 3 x (0.0625 + 0.1) = 0.4875; the next 0.0625 would pass 0.50
        self.assertLessEqual(g.spent, 0.50)
        self.assertEqual(res.stopped["engine"], "openai")
        self.assertAlmostEqual(g.by_engine["openai"] + g.by_engine["claude"], g.spent, places=6)

    def test_old_charge_and_refund_still_work(self):
        g = BudgetGuard(1.0)
        g.charge(0.4)
        with self.assertRaises(ProviderError):
            g.charge(0.7)
        g.refund(0.4)
        self.assertEqual(g.spent, 0.0)

    def test_backstop_still_stops_when_the_guard_is_loose(self):
        g = BudgetGuard(1000)
        e = FakeEngine("openai", g, est=0.01, real=0.0625)
        _, log = self.go(_order("C-BS"), [e], 1.00, pilot=False)
        self.assertGreater(log["spent_usd"], 1.0)
        self.assertEqual(len(self.read("C-BS", "answers.json")), 17)  # the paid answer that passed the cap is kept
        self.assertTrue(self.read("C-BS", "order-log.json")["stopped"]["backstop"])


# ---------------------------------------------------------------- 2. pilot first
class Pilot(Base):
    def engines(self, cap=50.0, **per):
        g = BudgetGuard(cap)
        return g, [FakeEngine("openai", g, **per.get("openai", {})), FakeEngine("claude", g, **per.get("claude", {}))]

    def test_pilot_ok_then_full_run_with_one_call_for_prompt_1(self):
        g, es = self.engines()
        order = _order("P-OK", engines=("openai", "claude"))
        res, log = self.go(order, es, 50.0)
        p1 = _first_prompt()
        for e in es:
            self.assertEqual(sum(1 for c in e.calls if c == (p1, 0)), 1)      # the pilot answer served the full run
            self.assertEqual(len(e.calls), 60)
        self.assertTrue(log["pilot"]["go"])
        self.assertEqual(set(log["pilot"]["engines"]), {"openai", "claude"})
        self.assertEqual(log["new_calls"], 120)
        self.assertEqual(res.score.total_answers, 120)

    def test_engine_at_2_5x_aborts_after_the_pilot_calls_only(self):
        g, es = self.engines(claude={"real": 0.125})
        with self.assertRaises(PilotFailed) as cm:
            self.go(_order("P-B", engines=("openai", "claude")), es, 50.0)
        self.assertEqual([len(e.calls) for e in es], [1, 1])
        self.assertAlmostEqual(cm.exception.spent, 0.05 + 0.125, places=6)
        self.assertIn("claude", str(cm.exception))
        row = cm.exception.details["engines"]["claude"]
        self.assertEqual((row["ok"], row["ratio"], row["measured"], row["estimate"]), (False, 2.5, 0.125, 0.05))
        self.assertTrue(cm.exception.details["engines"]["openai"]["ok"])
        log = self.read("P-B", "order-log.json")
        self.assertEqual(log["pilot"]["engines"]["claude"]["ratio"], 2.5)
        self.assertFalse(log["pilot"]["go"])
        self.assertEqual(len(self.read("P-B", "answers.json")), 2)          # pilot answers are kept
        self.assertAlmostEqual(log["spent_usd"], 0.175, places=4)
        self.assertFalse(cm.exception.details["retryable"])

    def test_pilot_call_failure_aborts(self):
        g, es = self.engines(claude={"fail": lambda n: True})
        with self.assertRaises(PilotFailed) as cm:
            self.go(_order("P-F", engines=("openai", "claude")), es, 50.0)
        self.assertEqual([len(e.calls) for e in es], [1, 1])
        self.assertIn("claude", str(cm.exception))
        self.assertTrue(cm.exception.details["retryable"])                   # a failed call proves nothing about price

    def test_empty_pilot_answer_aborts(self):
        g, es = self.engines(openai={"usage": "empty"})
        with self.assertRaises(PilotFailed) as cm:
            self.go(_order("P-E", engines=("openai", "claude")), es, 50.0)
        self.assertIn("empty answer", str(cm.exception))
        self.assertEqual([len(e.calls) for e in es], [1, 1])

    def test_pilot_without_usage_data_aborts_and_says_so(self):
        g, es = self.engines(openai={"usage": "none"})
        with self.assertRaises(PilotFailed) as cm:
            self.go(_order("P-N", engines=("openai", "claude")), es, 50.0)
        self.assertIn("cost cannot be measured", str(cm.exception))
        self.assertFalse(cm.exception.details["retryable"])
        self.assertEqual([len(e.calls) for e in es], [1, 1])

    def test_projected_total_over_the_cap_aborts_after_the_pilot_only(self):
        g = BudgetGuard(5.0)
        es = [FakeEngine("openai", g, est=0.02, real=0.05), FakeEngine("claude", g, est=0.02, real=0.05)]
        with self.assertRaises(OrderHeld) as cm:      # fits at the estimate (2.4 <= 4.25), not at the pilot's prices
            self.go(_order("P-T", engines=("openai", "claude")), es, 5.0)
        self.assertEqual([len(e.calls) for e in es], [1, 1])
        self.assertAlmostEqual(cm.exception.projected, 6.0, places=4)   # 2 x 60 x 0.05
        self.assertTrue(cm.exception.after_pilot)
        self.assertIn("after pilot", str(cm.exception))

    def test_ratio_boundary_1_19_passes_and_1_21_aborts(self):
        g, es = self.engines(openai={"real": 0.05 * 1.19})
        _, log = self.go(_order("P-119", engines=("openai", "claude")), es, 50.0)
        self.assertTrue(log["pilot"]["go"])
        g, es = self.engines(openai={"real": 0.05 * 1.21})
        with self.assertRaises(PilotFailed) as cm:
            self.go(_order("P-121", engines=("openai", "claude")), es, 50.0)
        self.assertEqual(cm.exception.details["engines"]["openai"]["ratio"], 1.21)
        self.assertEqual([len(e.calls) for e in es], [1, 1])

    def test_mock_mode_runs_no_pilot(self):
        _, log = run_order(_order("P-M", engines=("openai",), paid=False), mode="mock", out_dir=self.tmp.name)
        self.assertNotIn("pilot", log)


# ---------------------------------------------------------------- 3. measured prices
class MeasuredPrices(Base):
    def test_usage_cost_per_model_and_env_override(self):
        self.assertEqual(config.usage_cost("openai", 1_000_000, 0, 0, "gpt-6.2-sol"), 2.0)
        self.assertEqual(config.usage_cost("gemini", 0, 1_000_000, 0, "gemini-4-hydrogen"), 7.5)
        self.assertEqual(config.usage_cost("claude", 0, 0, 1000, "claude-sonnet-5-5"), 10.0)
        self.assertEqual(config.usage_cost("openai", 1_000_000, 0, 0, "some-new-model"), 2.0)      # no row: the engine's default model
        self.assertEqual(config.usage_cost("openai", 1_000_000, 0, 0), 2.0)
        with mock.patch.dict(os.environ, {"AIVIS_RATE_OPENAI_IN": "3", "AIVIS_RATE_OPENAI_OUT": "4",
                                          "AIVIS_RATE_OPENAI_SEARCH": "5"}):
            self.assertEqual(config.usage_cost("openai", 1_000_000, 1_000_000, 1000, "gpt-6.2-sol"), 12.0)
            self.assertEqual(config.usage_cost("claude", 1_000_000, 0, 0, "claude-sonnet-5-5"), 2.0)

    def test_no_dollar_rate_or_default_cap_changed(self):
        self.assertFalse(hasattr(config, "RATES") or hasattr(config, "RATES_BY_MODEL"))      # one table: aicore/models.json
        self.assertEqual({e: config.rates_for(e, config.DEFAULT_MODELS[e]) for e in config.DEFAULT_MODELS},
                         {"openai": {"in": 2.0, "out": 10.0, "search": 10.0},
                          "gemini": {"in": 1.5, "out": 7.5, "search": 14.0},
                          "claude": {"in": 2.0, "out": 10.0, "search": 10.0},
                          "muse": {"in": 1.25, "out": 4.25, "search": 2.5}})
        self.assertFalse(hasattr(config, "DEFAULT_CAP_USD"))      # the 12.00 literal is gone: caps are read at call time
        self.assertEqual(config.DEFAULT_ORDER_CAP_USD, 18.0)

    def test_per_call_defaults_are_measured_not_guessed(self):
        measured = {"openai": 0.0751, "gemini": 0.1217, "claude": 0.0511}  # 8 Dec 2026 Raleigh order (60 calls per engine)
        for e, v in measured.items():
            self.assertGreaterEqual(config.PAID_COST_PER_CALL[e], v / 2, e)
            self.assertLessEqual(config.PAID_COST_PER_CALL[e], v * 2, e)
        self.assertEqual(config.PAID_COST_PER_CALL, measured)

    def test_estimate_of_each_tier_with_the_new_defaults(self):
        per = sum(config.PAID_COST_PER_CALL.values())
        for plan, (n, r) in TIERS.items():
            self.assertAlmostEqual(estimate_cost(_order("E", plan=plan, engines=config.PAID_ENGINES)), per * n * r, places=4)
        self.assertAlmostEqual(estimate_cost(_order("E", engines=config.PAID_ENGINES)), 14.87, places=2)    # "check"
        self.assertAlmostEqual(estimate_cost(_order("E", plan="lean", engines=config.PAID_ENGINES)), 4.96, places=2)

    def test_check_tier_is_refused_at_the_default_cap_until_the_owner_raises_it(self):
        env = {k: "FAKE" for k in KEYS}
        env["AIVIS_ALLOW_PAID"] = "1"
        with mock.patch.dict(os.environ, env):
            o = _order("E-CAP", engines=config.PAID_ENGINES)
            with self.assertRaises(OrderHeld) as cm:                          # the backstop: a $12 cap cannot take 14.87
                build_providers(o, "paid", 12.0)
            self.assertIn("is over", str(cm.exception))
            build_providers(o, "paid", config.order_cap_usd())                # the $18 default takes it

    def test_log_has_per_engine_spend_that_sums_to_spent_usd(self):
        g = BudgetGuard(50)
        es = [FakeEngine("openai", g, real=0.04), FakeEngine("claude", g, real=0.06)]
        _, log = self.go(_order("M-1", engines=("openai", "claude")), es, 50.0)
        self.assertAlmostEqual(log["spent_by_engine"]["openai"], 60 * 0.04, places=4)
        self.assertAlmostEqual(sum(log["spent_by_engine"].values()), log["spent_usd"], places=3)
        self.assertEqual(log["estimate_by_engine"], {"openai": config.PAID_COST_PER_CALL["openai"],
                                                     "claude": config.PAID_COST_PER_CALL["claude"]})
        self.assertAlmostEqual(log["measured_per_call_by_engine"]["claude"], 0.06, places=6)
        self.assertEqual({a["model"] for a in self.read("M-1", "answers.json")}, {"m1"})

    def test_per_engine_spend_is_in_the_stop_and_pilot_abort_artifacts_too(self):
        g = BudgetGuard(1.0)
        self.go(_order("M-2"), [FakeEngine("openai", g, est=0.0125, real=0.0625)], 1.0, pilot=False)
        self.assertAlmostEqual(self.read("M-2", "order-log.json")["spent_by_engine"]["openai"], 1.0, places=4)
        g = BudgetGuard(50)
        with self.assertRaises(PilotFailed):
            self.go(_order("M-3"), [FakeEngine("openai", g, real=0.2)], 50.0)
        self.assertAlmostEqual(self.read("M-3", "order-log.json")["spent_by_engine"]["openai"], 0.2, places=4)


# ---------------------------------------------------------------- 4. reuse
class Reuse(Base):
    def setUp(self):
        super().setUp()
        p = mock.patch.dict(TIERS, {"check": (30, 1)})        # 30 answers per engine, as in the contract's example
        p.start()
        self.addCleanup(p.stop)

    def engine(self, cap, est=0.05, **kw):
        g = BudgetGuard(cap)
        return FakeEngine("openai", g, est=est, real=0.05, **kw)

    def test_stop_then_resume_then_free_then_fresh(self):
        oid = "R-1"
        e1 = self.engine(0.60, est=0.01)          # real 0.05 is 5x the estimate; 30 x 0.01 fits the hold line
        self.go(_order(oid), [e1], 0.60, pilot=False)
        self.assertEqual((len(e1.calls), len(self.read(oid, "answers.json"))), (12, 12))     # 12 of 30 saved

        e2 = self.engine(5.0)
        res, log = self.go(_order(oid), [e2], 5.0)
        self.assertEqual(len(e2.calls), 18)                                                  # only the 18 missing
        self.assertEqual((log["reused_answers"], log["new_calls"]), (12, 18))
        self.assertAlmostEqual(log["spent_usd"], 18 * 0.05, places=4)                        # new calls only
        self.assertEqual(res.score.total_answers, 30)
        self.assertEqual(len(self.read(oid, "answers.json")), 30)

        e3 = self.engine(5.0)
        res, log = self.go(_order(oid), [e3], 5.0)
        self.assertEqual(len(e3.calls), 0)                                                   # nothing asked
        self.assertEqual((log["reused_answers"], log["new_calls"], log["spent_usd"]), (30, 0, 0.0))
        self.assertEqual(res.score.total_answers, 30)
        self.assertEqual(len(self.read(oid, "answers.json")), 30)                            # still all stored

        e4 = self.engine(5.0)
        _, log = self.go(_order(oid), [e4], 5.0, fresh=True)
        self.assertEqual(len(e4.calls), 30)                                                  # everything again
        self.assertEqual(log["reused_answers"], 0)

    def test_a_parser_change_is_reflected_without_any_call(self):
        oid = "R-2"
        self.go(_order(oid), [self.engine(5.0)], 5.0)
        e = self.engine(5.0)
        with mock.patch("aivis.audit.find_mentions", return_value=[]):
            res, _ = self.go(_order(oid), [e], 5.0)
        self.assertEqual(len(e.calls), 0)
        self.assertTrue(all(ms == [] for _, ms, _ in res.records))

    def test_other_engine_model_or_prompt_is_not_reused(self):
        oid = "R-3"
        self.go(_order(oid), [self.engine(5.0)], 5.0)
        e = self.engine(5.0, model="other-model")                 # same engine, new model
        self.go(_order(oid), [e], 5.0, pilot=False)
        self.assertEqual(len(e.calls), 30)
        # another engine: a stored openai answer never serves claude
        g = BudgetGuard(5.0)
        c = FakeEngine("claude", g, real=0.05)
        self.go(_order(oid, engines=("claude",)), [c], 5.0, pilot=False)
        self.assertEqual(len(c.calls), 30)
        # another prompt text: stored answers whose prompt is not in the plan are ignored
        path = os.path.join(self.folder(oid), "answers.json")
        raw = json.load(open(path))
        for x in raw:
            x["prompt"] = "a different question: " + x["prompt"]
            x["provider"], x["model"] = "claude", "m1"
        json.dump(raw, open(path, "w"))
        g = BudgetGuard(5.0)
        c2 = FakeEngine("claude", g, real=0.05)
        self.go(_order(oid, engines=("claude",)), [c2], 5.0, pilot=False)
        self.assertEqual(len(c2.calls), 30)

    def test_shortfall_keeps_the_paid_answers_and_a_retry_asks_only_the_rest(self):
        oid = "R-4"
        e = self.engine(5.0, fail=lambda n: n % 2 == 1)           # every second call fails: 50% < 80%
        with self.assertRaises(AnswerShortfall):
            self.go(_order(oid), [e], 5.0, pilot=False)
        kept = len(self.read(oid, "answers.json"))
        self.assertEqual(kept, 10)             # the engine is dropped after 10 errors; its 10 paid answers are kept
        self.assertFalse(os.path.exists(os.path.join(self.folder(oid), "report.html")))
        e2 = self.engine(5.0)
        self.go(_order(oid), [e2], 5.0)
        self.assertEqual(len(e2.calls), 30 - kept)

    def test_no_answers_at_all_writes_nothing(self):
        e = self.engine(5.0, fail=lambda n: True)
        with self.assertRaises(OrderError):
            self.go(_order("R-5"), [e], 5.0, pilot=False)
        self.assertFalse(os.path.exists(self.folder("R-5")))

    def test_sample_path_is_unchanged(self):
        raw = [{"provider": "gemini", "mode": "web-search", "prompt": "best plumber in Columbus?", "intent": "best",
                "repeat": 0, "text": "1. Alpha Plumbing", "citations": ["https://x.example"]}]
        res = result_from_saved(get_niche(NICHE), CITY, "DrainMaster", raw, ROSTER)
        a = res.records[0][0]
        self.assertEqual((a.model, a.cost_usd, a.usage, a.citations), ("", 0.0, {}, ["https://x.example"]))
        self.assertEqual(res.score.total_answers, 1)

    def test_job_failure_carries_the_stored_answers_and_a_retry_reuses_them(self):
        od = {"order_id": "J-1", "business_name": "DrainMaster", "city": CITY, "niche": NICHE, "plan": "check",
              "paid": True, "paid_ref": "x", "engines": ["openai"]}
        e = self.engine(5.0, fail=lambda n: n % 2 == 1)
        with self.assertRaises(jobs.JobFailed) as cm:
            jobs.build_report(od, 5.0, providers=[e])
        txt = cm.exception.answers_json
        kept = len(json.loads(txt))
        self.assertEqual(kept, 10)
        e2 = self.engine(5.0)
        out = jobs.build_report(od, 5.0, providers=[e2], answers_json=txt)
        self.assertEqual(len(e2.calls), 30 - kept)
        self.assertIn("report.html", out)

    def test_job_failure_without_answers_has_none(self):
        od = {"order_id": "J-2", "business_name": "DrainMaster", "city": CITY, "niche": NICHE, "plan": "check",
              "paid": True, "paid_ref": "x", "engines": ["openai"]}
        with self.assertRaises(jobs.JobFailed) as cm:
            jobs.build_report(od, 5.0, providers=[self.engine(5.0, fail=lambda n: True)])
        self.assertIsNone(cm.exception.answers_json)


# ---------------------------------------------------------------- 5. dry-run pilot (CLI)
class DryRunPilot(Base):
    def setUp(self):
        super().setUp()
        fake_apis.POOLS["cur"] = ["Columbus Plumbing Pros", "Buckeye Drain & Rooter"]
        fake_apis.TARGET["name"] = "DrainMaster"
        fake_apis.CALLS.clear()
        env = {k: "FAKE" for k in KEYS}
        env["AIVIS_ALLOW_PAID"] = "1"
        p = mock.patch.dict(os.environ, env)
        p.start()
        self.addCleanup(p.stop)
        self.intake = os.path.join(self.tmp.name, "intake.json")
        json.dump({"order_id": "D-1", "business_name": "DrainMaster", "city": CITY, "niche": NICHE, "plan": "check"},
                  open(self.intake, "w"))

    def cli(self, *args, env=None):
        out = io.StringIO()
        with mock.patch.dict(os.environ, env or {}), mock.patch.object(urllib.request, "urlopen", fake_apis.fake_urlopen), \
                contextlib.redirect_stdout(out), mock.patch.object(signals, "fetch_and_analyze"):
            try:
                cli_main(["order", "--intake", self.intake, "--mode", "paid", "--out", self.tmp.name, *args])
                code = 0
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def test_pilot_prints_estimate_measured_ratio_verdict_and_calls_once_per_engine(self):
        code, text = self.cli("--dry-run", "--pilot", "--cap", "20", "--approve-fresh-paid")
        self.assertEqual(code, 0)
        self.assertEqual(len(fake_apis.CALLS), len(config.PAID_ENGINES))      # one call per engine, nothing else
        self.assertEqual({v for v, _ in fake_apis.CALLS}, set(config.PAID_ENGINES))
        self.assertEqual({p for _, p in fake_apis.CALLS}, {_first_prompt()})
        for e in config.PAID_ENGINES:
            self.assertIn(e, text)
        for word in ("estimate", "measured", "ratio", "GO", "projected full run", "cap $20.00",
                     "the full run was NOT started"):
            self.assertIn(word, text)
        self.assertEqual(len(json.load(open(os.path.join(self.tmp.name, "D-1", "pilot-answers.json")))), 3)
        self.assertFalse(os.path.exists(os.path.join(self.tmp.name, "D-1", "answers.json")))

    def test_exit_code_2_when_the_pilot_would_abort(self):
        code, text = self.cli("--dry-run", "--pilot", "--cap", "20", "--approve-fresh-paid", env={"AIVIS_COST_OPENAI": "0.01"})   # measured 1.7x
        self.assertEqual(code, 2)
        self.assertIn("NO-GO", text)
        self.assertEqual(len(fake_apis.CALLS), 3)
        code, text = self.cli("--dry-run", "--pilot", "--cap", "1", "--approve-fresh-paid")                                       # projected over cap
        self.assertEqual(code, 2)
        self.assertIn("projected", text)

    def test_plain_dry_run_makes_zero_calls(self):
        code, text = self.cli("--dry-run")
        self.assertEqual((code, len(fake_apis.CALLS)), (0, 0))
        self.assertIn("readiness", text)

    def test_pilot_without_dry_run_is_refused(self):
        code, _ = self.cli("--pilot")
        self.assertIn("--dry-run", str(code))
        self.assertEqual(len(fake_apis.CALLS), 0)

    def test_pilot_needs_the_gate_and_keys(self):
        with mock.patch.dict(os.environ, {"AIVIS_ALLOW_PAID": "0"}):
            code, _ = self.cli("--dry-run", "--pilot", "--cap", "20", "--approve-fresh-paid")
        self.assertIn("locked", str(code))
        self.assertEqual(len(fake_apis.CALLS), 0)

    def test_a_later_full_run_reuses_the_pilot_answers(self):
        self.cli("--dry-run", "--pilot", "--cap", "20", "--approve-fresh-paid")
        self.assertEqual(len(fake_apis.CALLS), 3)
        o = Order.from_dict({**json.load(open(self.intake)), "paid": True})
        with mock.patch.object(urllib.request, "urlopen", fake_apis.fake_urlopen), mock.patch.object(signals, "fetch_and_analyze"):
            run_order(o, mode="paid", cap_usd=20.0, approved_fresh_paid=True, out_dir=self.tmp.name, roster=[])
        p1 = _first_prompt()
        self.assertEqual(sum(1 for _, p in fake_apis.CALLS if p == p1), 3 + 3)   # 3 pilot calls + repeat 1; repeat 0 not asked again
        self.assertEqual(len(fake_apis.CALLS), 180)                              # 3 engines x 60; the pilot 3 were not repeated

    def test_cost_command_prints_the_new_numbers(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli_main(["cost", "--prompts", "30", "--repeats", "2"])
        self.assertIn("$0.0751", out.getvalue())
        self.assertIn("TOTAL per audit: $14.87", out.getvalue())

    def test_smoke_uses_the_same_guard(self):
        from aivis.smoke import run_smoke
        with mock.patch.object(fake_apis, "fake_urlopen", fake_apis.fake_urlopen):
            rows = run_smoke(["openai"], opener=fake_apis.fake_urlopen, approved_fresh_paid=True)
        self.assertTrue(rows[0]["ok"])
        self.assertTrue(rows[0]["usage"]["measured"])


if __name__ == "__main__":
    unittest.main()
