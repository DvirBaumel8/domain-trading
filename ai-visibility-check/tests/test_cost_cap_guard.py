"""CR 4a guard: the production cost switches and cap must fit together. Fails when the hold line (cap x hold ratio) is
below the estimated cost of the live switch set, so a cap without its matching switches cannot pass CI. $0, no network."""
import json, os, sys, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
from aivis import config, jobs  # noqa: E402

ORDER = json.load(open(os.path.join(HERE, "..", "engine", "tests", "fixtures", "golden", "r3", "raleigh-r3-order-log.json"),
                       encoding="utf-8"))["order"]
COST_ENV = ("AIVIS_GEMINI_MODE", "AIVIS_ROUNDS", "AIVIS_PROMPTS", "AIVIS_CONFIRM_MAX", "AIVIS_ORDER_CAP_USD", "AIVIS_HOLD_RATIO",
            "AIVIS_ANSWER_POOL_DIR", "AIVIS_COST_OPENAI", "AIVIS_COST_GEMINI", "AIVIS_COST_CLAUDE")
# Read on the VM (avc-app-1) by Gavriel, 16 Dec 2026 17:59 IST, names and values only. Update this when the VM changes.
LIVE = {"AIVIS_GEMINI_MODE": "memory", "AIVIS_ROUNDS": "adaptive", "AIVIS_PROMPTS": "24", "AIVIS_ORDER_CAP_USD": "6"}
PILOT_TOLERANCE = 1.2       # order.run_pilot aborts a call over 1.2 x its estimate: the worst price a run can go on with


def projected(env):
    with mock.patch.dict(os.environ, {k: v for k, v in os.environ.items() if k not in COST_ENV} | env, clear=True):
        cap = config.order_cap_usd()
        note = jobs.hold_message(ORDER, cap)
        from aivis.order import Order, tier, confirm_extra
        o = Order.from_dict(ORDER); n, r = tier(o)
        cost = config.project_cost(o.engines, n, r) + confirm_extra(o, o.engines)
        return cost, config.hold_at(cap), cap, note


class LiveSetGuard(unittest.TestCase):
    def test_live_set_projects_under_the_hold_line(self):
        cost, hold, cap, note = projected(LIVE)
        self.assertEqual(note, "")
        self.assertLessEqual(cost, hold, f"live switch set projects ${cost:.2f}, over the ${hold:.2f} hold line of the ${cap:.2f} cap")
        self.assertAlmostEqual(cost, 4.07, delta=0.01)       # the number reported to Gavriel on 16 Dec (item 4a)

    def test_live_set_fits_even_at_the_pilot_tolerance(self):
        cost, hold, _, _ = projected(LIVE)
        self.assertLessEqual(cost * PILOT_TOLERANCE, hold)

    def test_the_guard_trips_when_the_rounds_switch_is_lost(self):
        cost, hold, _, note = projected({**LIVE, "AIVIS_ROUNDS": "full"})
        self.assertGreater(cost, hold); self.assertTrue(note.startswith("held"))

    def test_code_defaults_fit_the_default_cap(self):
        cost, hold, _, note = projected({})
        self.assertEqual(note, ""); self.assertLessEqual(cost, hold)


class SampleWording(unittest.TestCase):
    def test_public_sample_names_no_question_or_repeat_count_that_a_switch_can_make_false(self):
        with open(os.path.join(HERE, "..", "site", "sample-report.html"), encoding="utf-8") as fh:
            page = fh.read()
        self.assertNotIn("30 questions with 2 repeats", page)
        self.assertIn("on that day&#x27;s paid-report settings", page)     # the run's own counts are dated facts
        self.assertIn(f"asks {config.PROMPTS_RANGE[0]} or more questions per assistant", page)


if __name__ == "__main__":
    unittest.main()
