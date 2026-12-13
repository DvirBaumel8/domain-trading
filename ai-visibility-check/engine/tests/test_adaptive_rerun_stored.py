"""An adaptive order re-run when round 1 is fully stored must finish (no fresh paid call is asked for)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_cost_cut as cc
from aivis import config
from aivis.order import run_order
from aivis.providers import BudgetGuard
from aivis.report_pro import render
from test_cost_control import ROSTER, _order


class AdaptiveRerun(cc.Base):
    def test_rerun_with_round_one_stored_completes_without_calls(self):
        named = {"openai": range(0, 14), "gemini": range(0, 14), "claude": range(0, 12)}
        with cc.env(**cc.RECOMMENDED, AIVIS_CONFIRM_MAX="0"):             # first run: round 1 stored, no confirmations
            g, qs = BudgetGuard(50), cc.questions(24)
            es = [cc.NamingEngine(e, g, qs, named.get(e, ()), (), model=config.model_for(e)) for e in cc.ENGINES]
            self.go(es, oid="RERUN-1")
        with cc.env(**cc.RECOMMENDED, AIVIS_CONFIRM_MAX="8"):
            res, log = run_order(_order("RERUN-1", engines=cc.ENGINES), mode="paid", out_dir=self.tmp.name, roster=ROSTER,
                                 purpose="customer_order", render=lambda r, **k: render(r, sample=False, **k))
        self.assertEqual(log["new_calls"], 0)
        self.assertEqual(log.get("confirm_calls"), 0)
        self.assertEqual(log.get("confirm_skipped"), "stored")
        self.assertTrue(os.path.exists(os.path.join(self.tmp.name, "RERUN-1", "report.html")))


if __name__ == "__main__":
    unittest.main()
