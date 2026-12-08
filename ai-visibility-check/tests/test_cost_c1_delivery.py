"""C1 in delivery: a paid order that does not fit its cap is HELD (queued, one alert, never failed, released by config),
and a run that hits its cap with answers in hand is delivered as PARTIAL. Fake engines, no network, no key."""
import os
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
import test_delivery as td  # noqa: E402
from aivis import config  # noqa: E402
from aivis.providers import BudgetGuard  # noqa: E402
from aivis.providers.base import Answer, Provider  # noqa: E402

server, delivery, fake_apis = td.server, td.delivery, td.fake_apis
RALEIGH = dict(config.PAID_COST_PER_CALL)


class FakeEngine(Provider):
    """A paid-provider stand-in: reserve() before the "network", settle() after (like providers/paid.py)."""
    paid, mode, model = True, "web-search", "m1"

    def __init__(self, name, guard, est, real):
        self.name, self.guard, self.est_cost_per_call, self.real, self.calls = name, guard, est, real, []
        guard.set_estimate(name, est)

    def ask(self, prompt, city="", run=0):
        self.guard.reserve(self.name)
        cost = self.real(len(self.calls))
        self.calls.append((prompt, run))
        self.guard.settle(self.name, cost, measured=True)
        u = {"input_tokens": 1000, "output_tokens": 100, "searches": 1, "cost_usd": cost, "measured": True}
        return Answer(self.name, self.model, prompt, "1. Plumber 1 LLC\n2. Plumber 2 LLC", [], self.mode, self.est_cost_per_call, run, u)


def engines(cap, scale_after_pilot=1.0):
    g = BudgetGuard(cap)
    return [FakeEngine(e, g, est=RALEIGH[e], real=lambda k, e=e: RALEIGH[e] if k == 0 else RALEIGH[e] * scale_after_pilot)
            for e in config.PAID_ENGINES]


class DeliveryCost(td.ServerCase):
    setUp, tearDown, paid_order, order, get = (td.DeliveryTests.setUp, td.DeliveryTests.tearDown,
                                               td.DeliveryTests.paid_order, td.DeliveryTests.order, td.DeliveryTests.get)

    def held_alerts(self):
        return [m for m in self.sent if "held" in m["text"]]

    def resume(self):
        return delivery.resume_orders(server.Store(), server.alert)

    def test_a_12_dollar_cap_holds_the_order_without_failing_it(self):
        os.environ["AIVIS_AUTORUN"] = "1"; os.environ["AIVIS_ORDER_CAP_USD"] = "12"
        os.environ.pop("AIVIS_HOLD_RATIO", None)
        oid, token = self.paid_order()
        o = self.order(oid)
        self.assertEqual(o["status"], "queued")
        self.assertTrue(o["status_note"].startswith("held"), o["status_note"])
        self.assertIn("projected $14.87 is over 85% of the $12.00 cap", o["status_note"])
        self.assertIn("AIVIS_ORDER_CAP_USD", o["status_note"]); self.assertIn("AIVIS_HOLD_RATIO", o["status_note"])
        self.assertEqual(fake_apis.CALLS, [])
        self.assertEqual(int(o.get("attempts") or 0), 0)
        self.assertEqual(float(o.get("spent_usd") or 0), 0.0)
        for _ in range(2):                                   # two resume passes: the order stays held, no new alert
            self.resume()
        o2 = self.order(oid)
        self.assertEqual((o2["status"], o2["status_note"], int(o2.get("attempts") or 0)), ("queued", o["status_note"], 0))
        self.assertEqual(len(self.held_alerts()), 1)
        self.assertFalse(any("failed" in m["text"] or "running" in m["text"] for m in self.sent))
        self.assertEqual(fake_apis.CALLS, [])
        self.assertEqual(self.get("/r/" + token)[0], 404)
        st, page, _ = self.get("/status/" + token)
        self.assertNotIn("held", page); self.assertNotIn("$", page)       # the customer page says only "being prepared"

    def test_raising_the_cap_releases_the_order_and_it_ends_ready(self):
        os.environ["AIVIS_AUTORUN"] = "1"; os.environ["AIVIS_ORDER_CAP_USD"] = "12"
        oid, _ = self.paid_order()
        self.resume()
        self.assertEqual(self.order(oid)["status"], "queued")
        os.environ["AIVIS_ORDER_CAP_USD"] = "18"                          # config change between two passes: no code change
        self.resume()
        o = self.order(oid)
        self.assertEqual(o["status"], "ready")
        self.assertEqual(len(fake_apis.CALLS), 180)
        self.assertNotIn("partial", o)
        self.assertEqual(len(self.held_alerts()), 1)

    def test_raising_the_ratio_releases_it_too(self):
        os.environ["AIVIS_AUTORUN"] = "1"; os.environ["AIVIS_ORDER_CAP_USD"] = "15"
        os.environ.pop("AIVIS_HOLD_RATIO", None)
        oid, _ = self.paid_order()
        self.assertTrue(self.order(oid)["status_note"].startswith("held"))
        os.environ["AIVIS_HOLD_RATIO"] = "1.0"
        self.resume()
        self.assertEqual(self.order(oid)["status"], "ready")

    def test_the_default_cap_runs_the_order(self):
        os.environ["AIVIS_AUTORUN"] = "1"
        os.environ.pop("AIVIS_ORDER_CAP_USD", None); os.environ.pop("AIVIS_HOLD_RATIO", None)
        oid, _ = self.paid_order()
        self.assertEqual(self.order(oid)["status"], "ready")
        self.assertEqual(len(fake_apis.CALLS), 180)
        self.assertEqual(self.held_alerts(), [])

    def test_the_cap_env_changes_the_gate_in_delivery_at_run_time(self):
        os.environ["AIVIS_AUTORUN"] = "1"
        os.environ["AIVIS_ORDER_CAP_USD"] = "12"
        oid, _ = self.paid_order()
        self.assertEqual(self.order(oid)["status"], "queued")
        os.environ["AIVIS_ORDER_CAP_USD"] = "20"
        delivery.run_job(server.Store(), oid, server.alert)
        self.assertEqual(self.order(oid)["status"], "ready")

    def test_autorun_missing_names_the_cap_only_when_it_is_invalid(self):
        os.environ["AIVIS_AUTORUN"] = "1"
        os.environ.pop("AIVIS_ORDER_CAP_USD", None)
        self.assertNotIn("AIVIS_ORDER_CAP_USD", delivery.autorun_missing())      # unset: the config default is valid
        for bad in ("abc", "0", "-1"):
            os.environ["AIVIS_ORDER_CAP_USD"] = bad
            self.assertIn("AIVIS_ORDER_CAP_USD", delivery.autorun_missing(), bad)

    def test_a_cap_stop_with_answers_is_delivered_partial(self):
        os.environ["AIVIS_ORDER_CAP_USD"] = "14.9"; os.environ["AIVIS_HOLD_RATIO"] = "1.0"
        oid, token = self.paid_order()                                         # autorun off: queued
        os.environ["AIVIS_AUTORUN"] = "1"
        es = engines(14.9, scale_after_pilot=1.4)                              # real cost 1.4x after the pilot
        delivery.run_job(server.Store(), oid, server.alert, providers_fn=lambda: es)
        o = self.order(oid)
        import re
        n = int(re.search(r"stopped after (\d+) of 180", o["partial_note"]).group(1))       # answers in the report
        self.assertTrue(100 <= n < 180, n)
        self.assertEqual((o["status"], o["partial"], o["partial_reason"], o["attempts"]), ("ready", True, "spend_cap", 1))
        self.assertIn(f"stopped after {n} of 180 answers", o["partial_note"])
        self.assertLessEqual(float(o["spent_usd"]), 14.9 + 1e-9)
        report = open(os.path.join(self.tmp, "reports", oid, "report.html"), encoding="utf-8").read()
        self.assertIn(f"Partial report: we stopped after {n} of 180 answers", report)
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "answers", oid + ".json")))      # kept privately for a top-up
        self.assertEqual(len([m for m in self.sent if "PARTIAL" in m["text"]]), 1)
        self.assertIn("ready (PARTIAL, spend_cap)", [m["text"] for m in self.sent if "PARTIAL" in m["text"]][0])
        self.assertFalse(any("failed" in m["text"] for m in self.sent))
        st, page, _ = self.get("/status/" + token)
        self.assertIn("Your report is ready", page); self.assertIn("partial report", page)
        self.assertEqual(self.get("/r/" + token)[0], 200)
        self.assertEqual(self.resume(), [])                                    # ready is never run again


if __name__ == "__main__":
    unittest.main()
