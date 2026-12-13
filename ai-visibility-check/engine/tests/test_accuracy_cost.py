"""R1 accuracy audit, part 1: cost numbers, the cap (fail closed), the hold line and the untouched cost constants. Offline."""
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from test_accuracy_plan import NoNetworkMixin
from aivis import config
from aivis.accuracy import cost
from aivis.order import PILOT_MAX_RATIO

ENGINES = ("openai", "gemini", "claude")


class Numbers(NoNetworkMixin, unittest.TestCase):
    def check_numbers(self):
        self.assertAlmostEqual(cost.base_cost(ENGINES, 4), 0.578, delta=0.0005)
        self.assertAlmostEqual(cost.confirm_allowance(ENGINES), 0.4506, delta=0.0005)
        self.assertAlmostEqual(cost.project_accuracy(ENGINES, 4), 1.0286, delta=0.001)
        self.assertEqual(cost.accuracy_cost_per_call("gemini"), 0.0183)

    def test_neither_env(self):
        self.check_numbers()

    def test_grounded_env_does_not_change_it(self):
        with mock.patch.dict(os.environ, {"AIVIS_GEMINI_MODE": "grounded"}):
            self.check_numbers()

    def test_memory_env_and_explicit_cost(self):
        with mock.patch.dict(os.environ, {"AIVIS_GEMINI_MODE": "memory", "AIVIS_COST_GEMINI": "0.0183"}):
            self.check_numbers()
        with mock.patch.dict(os.environ, {"AIVIS_COST_GEMINI": "0.0183"}):
            self.check_numbers()

    def test_gemini_cost_override_is_honoured(self):
        with mock.patch.dict(os.environ, {"AIVIS_COST_GEMINI": "0.0220"}):
            self.assertEqual(cost.accuracy_cost_per_call("gemini"), 0.022)
            self.assertAlmostEqual(cost.base_cost(ENGINES, 4), 4 * (0.0751 + 0.022 + 0.0511), places=4)

    def test_calls_follow_len_of_questions(self):
        self.assertAlmostEqual(cost.base_cost(ENGINES, 3), 0.4335, places=4)
        self.assertAlmostEqual(cost.project_accuracy(ENGINES, 3), 0.4335 + 0.4506, places=4)

    def test_allowance_is_priced_at_the_dearest_counted_engine(self):
        self.assertEqual(cost.confirm_allowance(("gemini",)), 0.0)
        self.assertAlmostEqual(cost.confirm_allowance(("claude", "gemini")), 6 * 0.0511, places=4)
        with mock.patch.dict(os.environ, {"AIVIS_COST_GEMINI": "5"}):
            self.assertAlmostEqual(cost.confirm_allowance(ENGINES), 0.4506, places=4)       # Gemini is never re-asked


class Cap(NoNetworkMixin, unittest.TestCase):
    def test_numeric_env(self):
        for raw, want in (("2.5", 2.5), ("1.0", 1.0), (" 3 ", 3.0), ("0.01", 0.01)):
            with mock.patch.dict(os.environ, {"AIVIS_ACCURACY_CAP_USD": raw}):
                self.assertEqual(config.accuracy_cap_usd(), want)

    def test_unset_empty_and_garbage_fail_closed(self):
        for raw in (None, "", "   ", "abc", "0", "-1", "-0.5", "nan", "NaN", "inf", "-inf", "1e999", "2,5", "$2"):
            env = {} if raw is None else {"AIVIS_ACCURACY_CAP_USD": raw}
            with mock.patch.dict(os.environ, env):
                if raw is None:
                    os.environ.pop("AIVIS_ACCURACY_CAP_USD", None)
                with self.assertRaises(ValueError, msg=repr(raw)):
                    config.accuracy_cap_usd()

    def test_proposed_cap_is_not_a_default(self):
        self.assertEqual(config.ACCURACY_CAP_PROPOSED_USD, 2.50)
        self.assertFalse(hasattr(config, "ACCURACY_CAP_DEFAULT_USD"))

    def test_hold_line(self):
        with mock.patch.dict(os.environ, {"AIVIS_ACCURACY_CAP_USD": "2.5"}):
            self.assertAlmostEqual(cost.hold_line(), 2.125, places=6)
            self.assertLess(cost.project_accuracy(ENGINES, 4), cost.hold_line())
        with mock.patch.dict(os.environ, {"AIVIS_ACCURACY_CAP_USD": "1.0"}):
            self.assertAlmostEqual(cost.hold_line(), 0.85, places=6)
            self.assertGreater(cost.project_accuracy(ENGINES, 4), config.hold_at(config.accuracy_cap_usd()))     # the order is held
        with mock.patch.dict(os.environ, {"AIVIS_ACCURACY_CAP_USD": "2.5", "AIVIS_ORDER_CAP_USD": "1"}):
            self.assertAlmostEqual(cost.hold_line(), 2.125, places=6)         # independent of the $149 cap

    def test_unset_cap_raises_in_hold_line(self):
        with self.assertRaises(ValueError):
            cost.hold_line()

    def test_max_seconds(self):
        for raw, want in (("", 600), ("abc", 600), ("59", 600), ("1201", 600), ("60", 60), ("1200", 1200), ("900", 900), ("-5", 600), ("9.5", 600)):
            with mock.patch.dict(os.environ, {"AIVIS_ACCURACY_MAX_SECONDS": raw}):
                self.assertEqual(config.accuracy_max_seconds(), want, raw)
        self.assertEqual(config.accuracy_max_seconds(), 600)
        self.assertEqual(config.ACCURACY_MAX_SECONDS_DEFAULT, 600)
        self.assertEqual(config.ACCURACY_CONFIRM_MAX, 6)

    def test_confirm_max_env_is_not_read(self):
        with mock.patch.dict(os.environ, {"AIVIS_CONFIRM_MAX": "30"}):
            self.assertAlmostEqual(cost.project_accuracy(ENGINES, 4), 1.0286, delta=0.001)


class ConstantsUnchanged(NoNetworkMixin, unittest.TestCase):
    def test_values_as_on_main(self):
        self.assertEqual(config.PAID_COST_PER_CALL, {"openai": 0.0751, "gemini": 0.1217, "claude": 0.0511})
        self.assertEqual(config.GEMINI_MEMORY_COST_PER_CALL, 0.0183)
        self.assertEqual(config.GEMINI_MEMORY_COST_PROFILE, {"in": 230, "out": 2392, "searches": 0})
        self.assertEqual(config.COST_PROFILE["gemini"], {"in": 231, "out": 2426, "searches": 7.37})
        self.assertEqual(config.COST_PROFILE["openai"], {"in": 20691, "out": 573, "searches": 2.8})
        self.assertEqual(config.COST_PROFILE["claude"], {"in": 15134, "out": 1017, "searches": 1.07})
        self.assertEqual(config.rates_for("gemini", config.DEFAULT_MODELS["gemini"]), {"in": 1.50, "out": 7.50, "search": 14.00})
        self.assertEqual(config.rates_for("openai", config.DEFAULT_MODELS["openai"]), {"in": 2.00, "out": 10.00, "search": 10.00})
        self.assertEqual(config.rates_for("claude", config.DEFAULT_MODELS["claude"]), {"in": 2.00, "out": 10.00, "search": 10.00})
        self.assertEqual(config.DEFAULT_ORDER_CAP_USD, 18.00)
        self.assertEqual(config.DEFAULT_HOLD_RATIO, 0.85)
        self.assertEqual(PILOT_MAX_RATIO, 1.2)
        self.assertEqual(config.DEFAULT_CONFIRM_MAX, 8)


if __name__ == "__main__":
    unittest.main()
