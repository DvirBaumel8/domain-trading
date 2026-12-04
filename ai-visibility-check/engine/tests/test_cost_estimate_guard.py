"""Round-0 item 1 (E): the pre-run estimate cannot drift from what a run really costs.

The 4 Dec Raleigh run: the estimate said $4.08 (60 x 0.068, from the old 0.025 / 0.018 / 0.025 guesses) and the same
order cost $14.32. The estimate now comes from ONE path (config.project_cost, measured per-call prices) and these tests
price the measured usage profile (tokens in, tokens out, searches per answer) through usage_cost, the way a real call is
priced, and fail when the table and the profile drift apart, or when a search / grounding fee is dropped.

NOTE (also in the PR): config.COST_PROFILE holds the measured Gemini search count (7.6) and the three measured totals;
its token counts and the openai / claude search counts are reconstructed to fit those totals, because the run's
answers.json (usage fields) was not available to this build. Replace them with that file's numbers.
"""
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from test_cost_control import FakeEngine, _order
from aivis import config
from aivis.order import OrderHeld, estimate_cost, run_order
from aivis.providers import BudgetGuard

ENGINES = config.PAID_ENGINES
OLD_TABLE = {"AIVIS_COST_OPENAI": "0.025", "AIVIS_COST_GEMINI": "0.018", "AIVIS_COST_CLAUDE": "0.025"}


def priced(engine, profile=None):
    """USD of one answer of this engine, from the usage profile, priced like a real call."""
    p = (profile or config.COST_PROFILE)[engine]
    return config.usage_cost(engine, p["in"], p["out"], p["searches"], config.model_for(engine))


def order_price(profile=None):
    return 60 * sum(priced(e, profile) for e in ENGINES)


class EstimateGuard(unittest.TestCase):
    def test_the_old_table_reproduces_the_gap(self):
        with mock.patch.dict(os.environ, OLD_TABLE):
            old = estimate_cost(_order("G-1", engines=ENGINES))
        self.assertAlmostEqual(old, 4.08, places=2)
        self.assertAlmostEqual(order_price(), 14.32, delta=0.1)                     # what the measured usage costs
        self.assertGreater(order_price() / old, 3.4)                                # 3.5x: the estimate was far off
        self.assertGreater(abs(old - order_price()) / order_price(), 0.05)          # so a 5% guard would have caught it

    def test_the_estimate_is_within_5_percent_of_the_measured_usage_price(self):
        est = estimate_cost(_order("G-2", engines=ENGINES))
        self.assertAlmostEqual(est, 14.32, delta=0.05)
        self.assertLessEqual(abs(est - order_price()) / order_price(), 0.05)        # any future drift fails here

    def test_each_profile_prices_back_to_the_table_within_1_percent(self):
        for e in ENGINES:
            self.assertLessEqual(abs(priced(e) - config.PAID_COST_PER_CALL[e]) / config.PAID_COST_PER_CALL[e], 0.01, e)

    def test_dropping_a_search_or_grounding_fee_fails_the_guard(self):
        no_search = {e: {**p, "searches": 0} for e, p in config.COST_PROFILE.items()}
        gem = config.COST_PROFILE["gemini"]
        fee = gem["searches"] * config.rates_for("gemini", config.model_for("gemini"))["search"] / 1000
        self.assertAlmostEqual(priced("gemini") - priced("gemini", no_search), fee, places=6)      # 7.6 searches x $14 / 1000
        self.assertGreater(fee / priced("gemini"), 0.5)                                            # Gemini's searches are most of its cost
        self.assertGreater(priced("gemini") - priced("gemini", no_search), 0.05)
        # the order without search fees no longer matches the estimate: the 5% guard above would fail
        self.assertGreater(abs(estimate_cost(_order("G-3", engines=ENGINES)) - order_price(no_search))
                           / order_price(no_search), 0.05)
        share = config.PAID_COST_PER_CALL["gemini"] / sum(config.PAID_COST_PER_CALL.values())
        self.assertAlmostEqual(share, 0.52, delta=0.01)       # Gemini is 52% of the order; its searches are most of that

    def test_plus_30_percent_is_held_by_the_pilot_before_the_run(self):
        per = dict(config.PAID_COST_PER_CALL)
        g = BudgetGuard(18.0)
        es = [FakeEngine(e, g, est=per[e], real=per[e] * 1.3) for e in ENGINES]       # the engines now cost 30% more
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, {"AIVIS_ORDER_CAP_USD": "18"}):
            os.environ.pop("AIVIS_HOLD_RATIO", None)
            with self.assertRaises(OrderHeld) as cm:
                run_order(_order("G-4", engines=ENGINES), mode="paid", out_dir=d, providers=es, purpose="customer_order")
        self.assertTrue(cm.exception.after_pilot)
        self.assertAlmostEqual(cm.exception.projected, 18.6, delta=0.05)               # 14.32 x 1.3 > 85% of 18
        self.assertEqual([len(e.calls) for e in es], [1, 1, 1])                          # the pilot only: never into the cap blind
        self.assertLess(g.spent, 1.0)


if __name__ == "__main__":
    unittest.main()
