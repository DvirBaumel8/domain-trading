"""CR-AVC-FREEMIUM-B1: the light monthly re-check (plan `lean`, 20 x 1 x 3 engines) against the measured price table and
the hold lines. Arithmetic only: no provider is built, no call is made."""
import os, unittest
from unittest import mock

from aivis import config
from aivis.jobs import hold_message
from aivis.order import TIERS, Order, estimate_cost, tier

ORDER = {"order_id": "ORD-261208-abcdef", "business_name": "Austin Dental Spa", "city": "Austin, TX", "niche": "dentist",
         "plan": "lean", "paid": True}


class MonthlyProjection(unittest.TestCase):
    def env(self, **kw):
        base = {k: v for k, v in os.environ.items() if not k.startswith("AIVIS_")}
        p = mock.patch.dict(os.environ, {**base, **kw}, clear=True)
        p.start(); self.addCleanup(p.stop)

    def test_lean_is_20_by_1_by_three_engines(self):
        self.assertEqual(tuple(TIERS["lean"]), (20, 1))
        self.assertEqual(tuple(config.PAID_ENGINES), ("openai", "gemini", "claude"))

    def test_memory_projection_is_the_formula_and_2_89(self):
        self.env(AIVIS_GEMINI_MODE="memory")
        want = config.project_cost(config.PAID_ENGINES, 20, 1)
        self.assertEqual(estimate_cost(Order.from_dict(ORDER)), want)
        self.assertAlmostEqual(want, 2.89, places=2)
        self.assertAlmostEqual(want, 20 * (0.0751 + 0.0183 + 0.0511), places=2)

    def test_grounded_projection_is_the_formula_and_4_96(self):
        self.env(AIVIS_GEMINI_MODE="grounded")
        want = config.project_cost(config.PAID_ENGINES, 20, 1)
        self.assertEqual(estimate_cost(Order.from_dict(ORDER)), want)
        self.assertAlmostEqual(want, 4.958, places=2)

    def test_hold_lines_at_caps_3_6_17_18(self):
        for mode, held_at in (("memory", {3}), ("grounded", {3})):
            self.env(AIVIS_GEMINI_MODE=mode)
            for cap in (3, 6, 17, 18):
                note = hold_message(ORDER, cap)
                self.assertEqual(bool(note), cap in held_at, (mode, cap, note))
        self.env(AIVIS_GEMINI_MODE="memory")
        self.assertAlmostEqual(config.hold_at(3), 2.55, places=4)     # memory 2.89 is over it
        self.assertAlmostEqual(config.hold_at(6), 5.10, places=4)     # grounded 4.96 is under it
        self.assertAlmostEqual(config.hold_at(17), 14.45, places=4)
        self.assertAlmostEqual(config.hold_at(18), 15.30, places=4)

    def test_rounds_and_prompts_switches_do_not_change_a_lean_run(self):
        self.env(AIVIS_GEMINI_MODE="memory")
        base = estimate_cost(Order.from_dict(ORDER))
        for rounds in ("full", "single", "adaptive"):
            self.env(AIVIS_GEMINI_MODE="memory", AIVIS_ROUNDS=rounds, AIVIS_PROMPTS="24", AIVIS_CONFIRM_MAX="9")
            o = Order.from_dict(ORDER)
            self.assertEqual(tier(o), (20, 1), rounds)
            self.assertEqual(estimate_cost(o), base, rounds)
            self.assertEqual(hold_message(ORDER, 6), "")


if __name__ == "__main__":
    unittest.main()
