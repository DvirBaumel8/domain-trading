"""CR-AVC-COST-CUT part 2 (COST-2): the shared answer pool. Injected clock, fake providers (one that raises if asked),
no paid call, no network."""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from aivis import config, pool as pl, report_parts
from aivis.order import run_order
from aivis.providers import BudgetGuard
from aivis.providers.base import Answer, Provider
from aivis.report import to_markdown
from aivis.report_pro import render
from test_cost_control import CITY, NICHE, ROSTER, FakeEngine, _order

T0 = dt.datetime(2026, 12, 8, 12, 0, tzinfo=dt.timezone.utc)
SWITCHES = ("AIVIS_ANSWER_POOL_DIR", "AIVIS_POOL_DAYS", "AIVIS_ROUNDS", "AIVIS_PROMPTS", "AIVIS_GEMINI_MODE",
            "AIVIS_ORDER_CAP_USD", "AIVIS_HOLD_RATIO", "AIVIS_CONFIRM_MAX")


def days(n):
    return lambda: T0 + dt.timedelta(days=n)


class Forbidden(Provider):
    """A provider that must never be asked."""
    paid = True
    mode = "web-search"

    def __init__(self, name, model="m1"):
        self.name, self.model, self.est_cost_per_call, self.asked = name, model, 0.01, 0

    def ask(self, prompt, city="", run=0):
        self.asked += 1
        raise AssertionError("the pool should have answered this; an engine was asked")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out, self.pool_dir = os.path.join(self.tmp.name, "orders"), os.path.join(self.tmp.name, "pool")
        patch = mock.patch.dict(os.environ)
        patch.start()
        self.addCleanup(patch.stop)
        for k in SWITCHES:
            os.environ.pop(k, None)

    def on(self, **kw):
        os.environ["AIVIS_ANSWER_POOL_DIR"] = self.pool_dir
        os.environ.update({k: str(v) for k, v in kw.items()})

    def go(self, order, engines, clock=T0, cap=5.0, **kw):
        return run_order(order, mode="paid", cap_usd=cap, approved_fresh_paid=True, out_dir=self.out, providers=engines,
                         roster=ROSTER, pool_clock=(lambda: clock) if isinstance(clock, dt.datetime) else clock,
                         pilot=False, render=render, **kw)

    def entries(self):
        return sorted(f for f in os.listdir(self.pool_dir) if f.endswith(".json")) if os.path.isdir(self.pool_dir) else []

    def engine(self, name="openai", **kw):
        return FakeEngine(name, BudgetGuard(5.0), est=0.01, real=0.01, **kw)


class PoolOff(Base):
    def test_off_by_default_writes_nothing_and_logs_nothing(self):
        e = self.engine()
        _, log = self.go(_order("ORD-A"), [e])
        self.assertEqual(len(e.calls), 60)
        self.assertFalse(os.path.exists(self.pool_dir))
        self.assertTrue(all(not k.startswith("pool_") for k in log))

    def test_zero_days_is_off(self):
        self.on(AIVIS_POOL_DAYS=0)
        self.go(_order("ORD-A"), [self.engine()])
        self.assertFalse(os.path.exists(self.pool_dir))

    def test_report_text_is_unchanged_with_the_pool_off(self):
        res, _ = self.go(_order("ORD-A"), [self.engine()])
        self.assertIsNone(res.pool_info)
        self.assertEqual(report_parts.pool_line(res), "")
        self.assertNotIn("collected", to_markdown(res))

    def test_settings(self):
        self.assertEqual((config.pool_dir(), config.pool_days()), ("", 7))
        for raw, want in (("14", 14), ("0", 0), ("x", 7), ("-1", 7), ("999", 7), ("", 7)):
            os.environ["AIVIS_POOL_DAYS"] = raw
            self.assertEqual(config.pool_days(), want, raw)


class Reuse(Base):
    def first(self):
        self.on()
        e = self.engine()
        res, log = self.go(_order("ORD-A"), [e], clock=T0)
        self.assertEqual((len(e.calls), len(self.entries())), (60, 60))
        return res, log

    def test_first_customer_pays_everything_and_fills_the_pool(self):
        _, log = self.first()
        self.assertEqual((log["pool_hits"], log["pool_misses"], log["pool_oldest_days"]), (0, 60, 0))

    def test_second_customer_three_days_later_makes_no_call(self):
        self.first()
        f = Forbidden("openai")
        res, log = self.go(_order("ORD-B", business_name="Alpha Plumbing"), [f], clock=days(3))
        self.assertEqual(f.asked, 0)
        self.assertEqual(log["spent_usd"], 0.0)
        self.assertEqual((log["pool_hits"], log["pool_misses"], log["pool_oldest_days"]), (60, 0, 3.0))
        self.assertEqual(log["projected_usd"], 0.0)
        self.assertEqual(log["new_calls"], 0)
        self.assertGreater(res.score.providers[0].target_hits, 0)      # re-scored for this customer's name
        html = render(res)
        self.assertIn("Answers collected on 2026-12-08 for businesses in your city and trade", html)
        self.assertIn("2026-12-08 for businesses in your city and trade", to_markdown(res))

    def test_the_first_customer_report_was_scored_for_the_first_customer(self):
        res, _ = self.first()
        self.assertEqual(res.score.providers[0].target_hits, 0)
        self.assertIn("Answers collected on 2026-12-08.", render(res))      # nothing reused: no "for businesses in your city" claim

    def test_eight_days_later_everything_is_stale_and_full_cost_again(self):
        self.first()
        before = self.entries()
        e = self.engine()
        _, log = self.go(_order("ORD-B", business_name="Alpha Plumbing"), [e], clock=days(8))
        self.assertEqual((len(e.calls), log["pool_hits"], log["pool_misses"]), (60, 0, 60))
        self.assertGreaterEqual(set(self.entries()), set(before))          # nothing deleted; the newer entries replace the old

    def test_exactly_at_the_window_still_hits_and_a_wider_window_reaches_further(self):
        self.first()
        _, log = self.go(_order("ORD-B"), [Forbidden("openai")], clock=days(7))
        self.assertEqual(log["pool_hits"], 60)
        self.on(AIVIS_POOL_DAYS=14)
        _, log = self.go(_order("ORD-C"), [Forbidden("openai")], clock=days(10))
        self.assertEqual(log["pool_hits"], 60)

    def test_a_stale_pool_does_not_delete_and_a_newer_answer_replaces(self):
        self.first()
        names = self.entries()
        self.go(_order("ORD-B"), [self.engine()], clock=days(9))
        self.assertEqual(self.entries(), names)
        with open(os.path.join(self.pool_dir, names[0]), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["collected_at"], (T0 + dt.timedelta(days=9)).isoformat(timespec="seconds"))

    def test_another_city_shares_nothing(self):
        self.first()
        e = self.engine()
        _, log = self.go(_order("ORD-B", city="Austin, TX"), [e], clock=days(1))
        self.assertEqual((len(e.calls), log["pool_hits"]), (60, 0))

    def test_another_model_never_hits(self):
        self.first()
        e = self.engine(model="m2")
        _, log = self.go(_order("ORD-B"), [e], clock=days(1))
        self.assertEqual((len(e.calls), log["pool_hits"]), (60, 0))

    def test_a_partly_pooled_order_pays_only_for_the_rest(self):
        self.on()
        self.go(_order("ORD-A"), [self.engine()], clock=T0, cap=5.0, fresh=True)
        for name in self.entries()[:10]:
            os.remove(os.path.join(self.pool_dir, name))
        e = self.engine()
        _, log = self.go(_order("ORD-B"), [e], clock=days(1))
        self.assertEqual((len(e.calls), log["pool_hits"], log["pool_misses"]), (10, 50, 10))
        self.assertAlmostEqual(log["projected_usd"], 0.10, places=4)
        self.assertEqual(log["pool_oldest_days"], 1.0)
        self.assertIn("50 of 60 answers were collected for businesses in your city and trade", render(_res(self, log)))

    def test_fresh_does_not_read_the_pool(self):
        self.first()
        e = self.engine()
        self.go(_order("ORD-B"), [e], clock=days(1), fresh=True)
        self.assertEqual(len(e.calls), 60)


def _res(case, log):      # the last run's result is not kept; rebuild the report from the order folder for the wording test
    from aivis.audit import result_from_saved
    from aivis.niches import get_niche
    with open(os.path.join(case.out, "ORD-B", "answers.json"), encoding="utf-8") as f:
        raw = json.load(f)
    res = result_from_saved(get_niche(NICHE), CITY, "DrainMaster",
                            [{**x, "intent": x["intent"]} for x in raw], ROSTER)
    res.pool_info = {"reused": log["pool_hits"], "answers": 60, "collected": "2026-12-09", "oldest": "2026-12-08"}
    return res


class Keys(Base):
    def put(self, p, engine="openai", model="m1", mode="web-search", prompt="q?", run=0, text="1. A\n2. B"):
        return p.put(engine, model, mode, prompt, run, Answer(engine, model, prompt, text, ["u"], mode, 0.0, run, {"cost_usd": 0.1}))

    def test_exact_key_only(self):
        p = pl.Pool(self.pool_dir, 7, days(0))
        self.assertTrue(self.put(p))
        self.assertIsNotNone(p.get("openai", "m1", "web-search", "q?", 0))
        for other in (("claude", "m1", "web-search", "q?", 0), ("openai", "m2", "web-search", "q?", 0),
                      ("openai", "m1", "model-memory", "q?", 0), ("openai", "m1", "web-search", "q?!", 0),
                      ("openai", "m1", "web-search", "q?", 1)):
            self.assertIsNone(p.get(*other), other)

    def test_the_entry_keeps_text_citations_usage_and_no_customer_data(self):
        p = pl.Pool(self.pool_dir, 7, days(0))
        self.put(p)
        a = p.get("openai", "m1", "web-search", "q?", 0)
        self.assertEqual((a.text, a.citations, a.usage), ("1. A\n2. B", ["u"], {"cost_usd": 0.1, "reused": True}))
        raw = open(os.path.join(self.pool_dir, self.entries()[0]), encoding="utf-8").read()
        self.assertNotIn("DrainMaster", raw)

    def test_a_google_grounded_gemini_answer_is_never_written_or_read(self):
        p = pl.Pool(self.pool_dir, 7, days(0))
        self.assertFalse(self.put(p, engine="gemini", mode="web-search"))
        self.assertEqual(self.entries(), [])
        self.assertTrue(self.put(p, engine="gemini", mode="model-memory"))
        # a planted grounded entry under the grounded key is still not read
        key = p.key("gemini", "m1", "web-search", "q?", 0)
        os.makedirs(self.pool_dir, exist_ok=True)
        with open(os.path.join(self.pool_dir, key + ".json"), "w", encoding="utf-8") as f:
            json.dump({"v": 1, "provider": "gemini", "model": "m1", "mode": "web-search", "prompt": "q?", "round": 1,
                       "text": "x", "collected_at": T0.isoformat()}, f)
        self.assertIsNone(p.get("gemini", "m1", "web-search", "q?", 0))
        self.assertIsNotNone(p.get("gemini", "m1", "model-memory", "q?", 0))

    def test_in_a_run_gemini_grounded_is_not_pooled_but_memory_is(self):
        self.on()
        g, m = self.engine("gemini"), self.engine("gemini")
        m.mode = "model-memory"
        self.go(_order("ORD-A", engines=("gemini",)), [g])
        self.assertEqual(self.entries(), [])
        self.go(_order("ORD-B", engines=("gemini",)), [m], fresh=True)
        self.assertEqual(len(self.entries()), 60)

    def test_blank_answers_are_not_pooled(self):
        self.on()
        p = pl.Pool(self.pool_dir, 7, days(0))
        self.assertFalse(self.put(p, text="  "))

    def test_unreadable_entries_are_a_miss(self):
        p = pl.Pool(self.pool_dir, 7, days(0))
        self.put(p)
        path = os.path.join(self.pool_dir, self.entries()[0])
        for junk in ("not json", "[]", json.dumps({"v": 1})):
            with open(path, "w", encoding="utf-8") as f:
                f.write(junk)
            self.assertIsNone(p.get("openai", "m1", "web-search", "q?", 0))

    def test_a_future_entry_is_not_read(self):
        p = pl.Pool(self.pool_dir, 7, days(5))
        self.put(p)
        self.assertIsNone(pl.Pool(self.pool_dir, 7, days(0)).get("openai", "m1", "web-search", "q?", 0))


class CapStop(Base):
    def test_a_cap_stop_after_40_calls_leaves_exactly_those_40(self):
        self.on()
        e = FakeEngine("openai", BudgetGuard(2.5), est=0.0125, real=0.0625)
        _, log = self.go(_order("ORD-A"), [e], cap=2.5)
        self.assertEqual(len(e.calls), 40)
        self.assertEqual(len(self.entries()), 40)
        self.assertEqual(log["pool_misses"], 40)


class Adaptive(Base):
    def test_a_fully_pooled_adaptive_order_still_confirms_with_real_providers(self):
        self.on(AIVIS_ROUNDS="adaptive", AIVIS_PROMPTS="20", AIVIS_CONFIRM_MAX="2")
        e = self.engine(text="1. DrainMaster\n2. Alpha Plumbing")
        self.go(_order("ORD-A"), [e], clock=T0)
        self.assertEqual(len(e.calls), 22)                      # 20 round-1 calls, 2 re-asks
        f = Forbidden("openai")
        _, log = self.go(_order("ORD-B"), [f], clock=days(2))
        self.assertEqual(f.asked, 0)                            # the re-asks are pooled too (same question, round 2)
        self.assertEqual((log["pool_hits"], log["spent_usd"]), (22, 0.0))


if __name__ == "__main__":
    unittest.main()
