"""Monthly plan, B1: one payment, one run. Cycle 1 from the intake, later cycles from the saved profile, replays and
crash-resumes make no second order and no second run."""
import re
from unittest import mock

from monthly_base import BUYER, SUB, SUB2, MonthlyBase, delivery, monthly, server


class CycleOne(MonthlyBase):
    def test_matched_intake_runs_one_lean_order(self):
        seen = []
        orig = delivery.run_job

        def spy(store, oid, alert, *a, **k):
            seen.append(store.get(f"orders/{oid}.json")[0]); return orig(store, oid, alert, *a, **k)
        with mock.patch.object(delivery, "run_job", spy):
            oid = self.first_cycle()
        self.assertEqual(len(seen), 1)
        self.assertEqual((seen[0]["plan"], seen[0]["subscription_id"], seen[0]["cycle"]), ("lean", SUB, 1))
        self.assertEqual(len(self.engine_calls), 1)
        o = self.store().get(f"orders/{oid}.json")[0]
        self.assertEqual((o["status"], o["paid_ref"]), ("ready", "pol_m1"))
        sub = self.sub()
        self.assertEqual(sub["profile"]["business"], "DrainMaster")
        self.assertEqual(sub["profile"]["email_key"], server.email_key(BUYER))
        self.assertNotIn(BUYER, str(sub))
        self.assertEqual([(c["ref"], c["n"], c["state"]) for c in sub["cycles"]], [("pol_m1", 1, "paid")])
        self.assertEqual(len(sub["token"]), 22)

    def test_replays_make_no_second_order_or_run(self):
        oid = self.first_cycle()
        self.mpay("pol_m1", mid="evt-pol_m1")                      # the same webhook id
        self.mpay("pol_m1", mid="a-new-webhook-id")                # the same body, a new id
        self.assertEqual(len(self.engine_calls), 1); self.assertEqual(len(self.sub_orders()), 1)
        self.assertEqual(len(self.sub()["cycles"]), 1)
        self.assertEqual(self.sub_orders()[0]["order_id"], oid)

    def crash_at(self, target, attr, first_ref="pol_m1"):
        """The event fails once at `target.attr`, then the same webhook is delivered again."""
        self.intake()
        real, n = getattr(target, attr), []

        def boom(*a, **k):
            if not n:
                n.append(1); raise RuntimeError("crash")
            return real(*a, **k)
        with mock.patch.object(target, attr, boom):
            with self.assertRaises(RuntimeError):
                self.mpay(first_ref)
            code, res = self.mpay(first_ref)                       # the retry of the same webhook id
        self.assertEqual((code, res["status"]), (200, "paid"))
        self.assertEqual(len(self.engine_calls), 1); self.assertEqual(len(self.sub_orders()), 1)
        self.assertEqual(len(self.sub()["cycles"]), 1)

    def test_crash_resume_after_the_match(self):
        self.crash_at(monthly, "attach")

    def test_crash_resume_before_delivery(self):
        self.crash_at(server, "pay_report")

    def test_crash_resume_when_the_cycle_is_recorded(self):
        self.crash_at(monthly, "add_cycle")

    def test_no_intake_alerts_and_the_late_intake_runs_it_as_lean(self):
        code, res = self.mpay("pol_late")
        self.assertEqual(res["status"], "unmatched"); self.assertEqual(self.engine_calls, [])
        self.assertTrue(any("UNMATCHED" in t and "intake form" in t for t in self.texts()))
        oid, _ = self.intake()
        o = self.store().get(f"orders/{oid}.json")[0]
        self.assertEqual((o["plan"], o["subscription_id"], o["cycle"], o["status"]), ("lean", SUB, 1, "ready"))
        self.assertEqual(len(self.engine_calls), 1)
        self.assertEqual([c["ref"] for c in self.sub()["cycles"]], ["pol_late"])
        self.assertEqual(self.sub()["profile"]["city"], "Columbus, OH")


class LaterCycles(MonthlyBase):
    def test_cycle_two_needs_no_intake_and_runs_once(self):
        first = self.first_cycle()
        code, res = self.hook(self.mbody("pol_m2", reason="subscription_cycle", extra={"created_at": "2026-12-08T10:00:00Z"}), "evt-m2")
        self.assertEqual(res["status"], "paid")
        self.assertEqual(len(self.engine_calls), 2)
        orders = self.sub_orders()
        self.assertEqual([o["cycle"] for o in orders], [1, 2])
        o2 = orders[1]
        self.assertNotEqual(o2["order_id"], first)
        self.assertRegex(o2["order_id"], r"ORD-\d{6}-[a-f0-9]{6}")
        self.assertEqual((o2["plan"], o2["order_type"], o2["paid"], o2["paid_ref"], o2["business_name"], o2["email"]),
                         ("lean", "base", True, "pol_m2", "DrainMaster", BUYER))
        self.assertNotEqual(o2["token"], orders[0]["token"])
        self.assertEqual(o2["status"], "ready")
        self.assertEqual([(c["n"], c["ref"]) for c in self.sub()["cycles"]], [(1, "pol_m1"), (2, "pol_m2")])
        before = self.sub()
        self.hook(self.mbody("pol_m2", reason="subscription_cycle"), "replay-m2")
        self.assertEqual(self.sub(), before); self.assertEqual(len(self.engine_calls), 2)
        self.assertEqual(len(self.sub_orders()), 2)

    def test_order_id_does_not_depend_on_the_clock(self):
        self.first_cycle()
        body = self.mbody("pol_m2", reason="subscription_cycle", extra={"created_at": "2026-12-08T10:00:00Z"})
        real, n = delivery.register_token, []

        def boom(*a, **k):
            if not n:
                n.append(1); raise RuntimeError("crash")
            return real(*a, **k)
        with mock.patch.object(delivery, "register_token", boom):
            with self.assertRaises(RuntimeError):
                self.hook(body, "evt-m2")
            import datetime
            self.clock = datetime.datetime(2026, 12, 20, 9, 0)           # the retry lands on a later day
            self.hook(body, "evt-m2")
        orders = self.sub_orders()
        self.assertEqual([o["cycle"] for o in orders], [1, 2])
        self.assertTrue(orders[1]["order_id"].startswith("ORD-261208-"), orders[1]["order_id"])
        self.assertEqual(len(self.engine_calls), 2)
        self.assertEqual(delivery.order_for_token(self.store(), orders[1]["token"])[0], orders[1]["order_id"])

    def test_crash_after_the_order_before_the_cycle_record(self):
        self.first_cycle()
        body = self.mbody("pol_m2", reason="subscription_cycle")
        real, n = monthly.add_cycle, []

        def boom(*a, **k):
            if not n:
                n.append(1); raise RuntimeError("crash")
            return real(*a, **k)
        with mock.patch.object(monthly, "add_cycle", boom):
            with self.assertRaises(RuntimeError):
                self.hook(body, "evt-m2")
            self.hook(body, "evt-m2")
        self.assertEqual(len(self.sub_orders()), 2); self.assertEqual(len(self.engine_calls), 2)
        self.assertEqual(len(self.sub()["cycles"]), 2)

    def test_cycle_without_a_profile_alerts_once_and_runs_nothing(self):
        code, res = self.mpay("pol_c2", reason="subscription_cycle", sid=SUB2)
        self.assertEqual(res["status"], "unmatched")
        self.mpay("pol_c2", reason="subscription_cycle", sid=SUB2, mid="again")
        self.assertEqual(self.engine_calls, []); self.assertEqual(self.sub_orders(SUB2), [])
        self.assertEqual(len([t for t in self.texts() if "no saved profile" in t]), 1)
        self.intake()                                         # a later intake never takes a renewal payment
        self.assertEqual(self.engine_calls, [])
        self.assertFalse(any(o.get("paid_ref") == "pol_c2" for o in self.orders()))

    def test_two_subscribers_do_not_mix(self):
        self.first_cycle("pol_a", "a@example.com")
        self.intake("b@example.com")
        self.assertEqual(self.mpay("pol_b", sid=SUB2, email="b@example.com")[1]["status"], "paid")
        self.assertEqual(len(self.sub_orders(SUB)), 1); self.assertEqual(len(self.sub_orders(SUB2)), 1)
        self.assertTrue(re.fullmatch(r"[A-Za-z0-9_-]{22}", self.sub(SUB)["token"]))
        self.assertNotEqual(self.sub(SUB)["token"], self.sub(SUB2)["token"])
