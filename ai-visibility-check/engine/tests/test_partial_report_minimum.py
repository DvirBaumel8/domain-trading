"""A cap-stop partial report needs at least 20% of the planned answers and one usable engine; below that the run fails
with the answers kept (as with zero answers)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_cost_c1 as c1
from aivis.order import CapExceeded
from aivis.providers import BudgetGuard
from test_cost_control import FakeEngine, _order


class PartialMinimum(c1.Base):
    def test_one_answer_is_not_a_report(self):
        g = BudgetGuard(6.0)
        es = [FakeEngine(n, g, est=0.05, real=lambda k: 0.05 if k == 0 else 5.90) for n in ("openai", "claude")]
        with c1.env(AIVIS_ORDER_CAP_USD=6.0, AIVIS_HOLD_RATIO=1.0), self.assertRaises(CapExceeded) as cm:
            self.run_paid(_order("PM-1", engines=("openai", "claude")), es, purpose="customer_order")
        self.assertFalse(self.exists("PM-1", "report.html"))
        self.assertTrue(0 < len(self.read("PM-1", "answers.json")) < 24)     # the paid answers are kept
        self.assertIn("answers kept", str(cm.exception))

    def test_a_run_past_twenty_percent_still_delivers(self):
        g = BudgetGuard(6.0)
        es = [FakeEngine(n, g, est=0.05, real=lambda k: 0.05 if k == 0 else 0.07) for n in ("openai", "claude")]
        with c1.env(AIVIS_ORDER_CAP_USD=6.0, AIVIS_HOLD_RATIO=1.0):
            res, log = self.run_paid(_order("PM-2", engines=("openai", "claude")), es, purpose="customer_order")
        self.assertGreaterEqual(log["partial"]["answers"], 0.2 * log["partial"]["expected"])
        self.assertTrue(self.exists("PM-2", "report.html"))


if __name__ == "__main__":
    unittest.main()
