"""Numeric env values must be finite; the budget projection never drops below the engine estimate after a cheap call."""
import os
import unittest
from unittest import mock

from aivis import config
from aivis.providers.base import BudgetGuard


class FiniteNumbers(unittest.TestCase):
    def test_nan_and_inf_are_rejected(self):
        for bad in ("nan", "NaN", "inf", "-inf", "Infinity"):
            with mock.patch.dict(os.environ, {"AIVIS_TEST_NUM": bad}):
                with self.assertRaises(ValueError, msg=bad):
                    config._num("AIVIS_TEST_NUM", 1.0)

    def test_normal_numbers_still_pass(self):
        with mock.patch.dict(os.environ, {"AIVIS_TEST_NUM": "2.5"}):
            self.assertEqual(config._num("AIVIS_TEST_NUM", 1.0), 2.5)


class Projection(unittest.TestCase):
    def test_a_cheap_call_does_not_lower_the_projection(self):
        g = BudgetGuard(1.0, {"openai": 0.05})
        g.settle("openai", 0.001)           # one unusually cheap measured call
        self.assertEqual(g.projected("openai"), 0.05)

    def test_a_dearer_call_raises_it(self):
        g = BudgetGuard(1.0, {"openai": 0.05})
        g.settle("openai", 0.09)
        self.assertEqual(g.projected("openai"), 0.09)


if __name__ == "__main__":
    unittest.main()
