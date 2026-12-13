"""A counter that cannot be read must refuse spend and must never be overwritten with a zero record."""
import json
import unittest

from aivis import free_caps

NOW = 1_780_000_000.0


class FailClosed(unittest.TestCase):
    def _led(self, stored, fail):
        saved = []

        def load(p, m):
            if fail["on"]:
                raise OSError("store down")
            return stored.get((p, m))

        def save(p, m, rec):
            saved.append((p, m, dict(rec)))
            stored[(p, m)] = dict(rec)
        return free_caps.CapLedger(clock=lambda: NOW, load=load, save=save), saved

    def test_unreadable_month_refuses_and_is_not_overwritten(self):
        month = free_caps.month_key(NOW)
        stored = {("openai", month): {"provider": "openai", "month": month, "calls": 9, "searches": 0,
                                      "input_tokens": 0, "output_tokens": 0, "spent_usd": 3.5, "alerted": False}}
        fail = {"on": True}
        led, saved = self._led(stored, fail)
        self.assertFalse(led.try_reserve("openai", 0.01))
        led.flush()
        self.assertEqual(saved, [])
        fail["on"] = False                       # the store comes back: the real total is used again
        self.assertAlmostEqual(led.spent("openai"), 3.5)

    def test_flush_never_lowers_stored_totals(self):
        month = free_caps.month_key(NOW)
        stored = {}
        fail = {"on": False}
        led, saved = self._led(stored, fail)
        self.assertTrue(led.try_reserve("openai", 0.01))      # memory: 0.01
        stored[("openai", month)] = {"provider": "openai", "month": month, "calls": 5, "searches": 0,
                                     "input_tokens": 0, "output_tokens": 0, "spent_usd": 2.0, "alerted": False}
        led.flush()
        self.assertGreaterEqual(saved[-1][2]["spent_usd"], 2.0)
        self.assertGreaterEqual(saved[-1][2]["calls"], 5)

    def test_unreadable_day_refuses_checks(self):
        def boom(d):
            raise OSError("down")
        wrote = []
        led = free_caps.CapLedger(clock=lambda: NOW, load_day=boom, save_day=lambda d, r: wrote.append(r))
        self.assertFalse(led.claim_check())
        led.flush()
        self.assertEqual(wrote, [])
        json.dumps(wrote)


if __name__ == "__main__":
    unittest.main()
