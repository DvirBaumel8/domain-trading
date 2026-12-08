"""Monthly plan, B1: the order cap and hold line apply unchanged, and the monthly ceiling (gate and settle pair)."""
import datetime, os
from unittest import mock

from monthly_base import MonthlyBase, agency, delivery, monthly, products, server
from aivis import config

AG_ORDER = {"order_id": "ORD-261208-aaaaaa", "bundle_id": "B1", "business_name": "Austin Dental Spa", "city": "Austin, TX",
            "niche": "dentist", "plan": "check"}
M_ORDER = {"order_id": "ORD-261208-bbbbbb", "subscription_id": "sub_test_0000000001", "business_name": "Austin Dental Spa",
           "city": "Austin, TX", "niche": "dentist", "plan": "lean"}


class HoldAndCap(MonthlyBase):
    def test_not_held_at_a_6_dollar_cap_and_ordinary_limits_apply(self):
        os.environ["AIVIS_ORDER_CAP_USD"] = "6"
        oid = self.first_cycle()
        o = self.store().get(f"orders/{oid}.json")[0]
        self.assertEqual((o["status"], len(self.engine_calls)), ("ready", 1))

    def test_held_at_a_3_dollar_cap_with_no_provider_call(self):
        os.environ["AIVIS_ORDER_CAP_USD"] = "3"
        self.intake()
        self.assertEqual(self.mpay("pol_m1")[1]["status"], "paid")
        o = self.sub_orders()[0]
        self.assertEqual(self.engine_calls, [])
        self.assertEqual(o["status"], "queued"); self.assertTrue(o["status_note"].startswith("held"), o["status_note"])
        self.assertEqual(self.runs(), 0)                                      # no provider was called at all
        self.assertTrue(any("held" in t for t in self.texts()))

    def test_rounds_and_prompts_do_not_change_a_monthly_run(self):
        os.environ.update({"AIVIS_ROUNDS": "adaptive", "AIVIS_PROMPTS": "24", "AIVIS_ORDER_CAP_USD": "6"})
        seen = []
        with mock.patch("aivis.jobs.build_report", lambda od, *a, **k: seen.append(od) or {
                "report.html": "x", "answers.json": "[]", "order-log.json": "{}", "spent_usd": 2.9}):
            self.first_cycle()
        self.assertEqual(len(seen), 1)
        from aivis.order import Order, tier
        self.assertEqual(tier(Order.from_dict(seen[0])), (20, 1))
        self.assertEqual(round(monthly._estimate(seen[0]), 4), config.project_cost(config.PAID_ENGINES, 20, 1))


class Ceiling(MonthlyBase):
    def ready_order(self, ref="pol_m1", sid="sub_test_0000000001", email=None):
        self.intake(email or "ceil@example.com") if email else self.intake()
        return self.mpay(ref, sid=sid, **({"email": email} if email else {}))

    def led(self, month="2026-12"):
        return (self.store().get(f"monthly_spend/{month}.json")[0] or {}).get("orders", {})

    def test_unset_invalid_or_zero_waits_with_one_alert(self):
        for v in (None, "abc", "0", "-5", "nan"):
            with self.subTest(v=v):
                os.environ.pop("AIVIS_MONTHLY_PLAN_CAP_USD", None)
                if v is not None:
                    os.environ["AIVIS_MONTHLY_PLAN_CAP_USD"] = v
                self.setUp_clean()
                self.ready_order("pol_" + str(abs(hash(v)) % 10 ** 6))
                o = self.sub_orders()[0]
                self.assertEqual((o["status"], o["status_note"]), ("queued", "waiting: monthly limit not set"))
                self.assertEqual(self.engine_calls, []); self.assertEqual(self.runs(), 0)
                self.assertEqual(len([t for t in self.texts() if "monthly limit not set" in t]), 1)

    def setUp_clean(self):
        import shutil, tempfile
        shutil.rmtree(self.tmp, ignore_errors=True)
        self.tmp = tempfile.mkdtemp(); server.LOCAL_ORDERS = self.tmp
        self.sent.clear(); self.engine_calls.clear()

    def test_a_number_that_fits_runs_and_settle_replaces_the_reservation(self):
        self.ready_order()
        o = self.sub_orders()[0]
        self.assertEqual(o["status"], "ready")
        self.assertEqual(self.led(), {o["order_id"]: 2.9})            # the real spend (the fake engine's), not the estimate
        self.assertAlmostEqual(monthly._estimate(o), 2.89, places=2)

    def test_a_run_that_would_pass_the_number_waits_then_the_next_month_releases_it(self):
        os.environ["AIVIS_MONTHLY_PLAN_CAP_USD"] = "4"
        self.ready_order()
        self.assertEqual(self.sub_orders()[0]["status"], "ready")           # 2.9 spent
        self.intake("two@example.com")
        self.mpay("pol_m2", sid="sub_test_0000000002", email="two@example.com")
        o2 = self.sub_orders("sub_test_0000000002")[0]
        self.assertEqual((o2["status"], o2["status_note"]), ("queued", "waiting: monthly limit reached"))
        self.assertEqual(len(self.engine_calls), 1)
        self.utc = datetime.datetime(2027, 1, 1, 0, 5, tzinfo=datetime.timezone.utc)
        self.assertEqual(delivery.resume_orders(self.store(), server.alert), [o2["order_id"]])
        self.assertEqual(self.store().get(f"orders/{o2['order_id']}.json")[0]["status"], "ready")
        self.assertEqual(len(self.engine_calls), 2)
        self.assertIn(o2["order_id"], self.led("2027-01"))

    def test_raising_the_number_releases_a_waiting_run(self):
        os.environ["AIVIS_MONTHLY_PLAN_CAP_USD"] = "1"
        self.ready_order()
        self.assertEqual(self.engine_calls, [])
        os.environ["AIVIS_MONTHLY_PLAN_CAP_USD"] = "30"
        delivery.resume_orders(self.store(), server.alert)
        self.assertEqual(len(self.engine_calls), 1)

    def test_a_retry_of_one_order_reserves_once(self):
        st = self.store()
        self.assertEqual(monthly.gate(st, M_ORDER), ""); self.assertEqual(monthly.gate(st, M_ORDER), "")
        self.assertEqual(list(self.led()), [M_ORDER["order_id"]])
        self.utc = datetime.datetime(2027, 1, 1, 0, 5, tzinfo=datetime.timezone.utc)     # across the month end it still passes
        self.assertEqual(monthly.gate(st, M_ORDER), ""); self.assertEqual(self.led("2027-01"), {})

    def test_settle_across_the_month_end_stays_in_the_month_of_the_reservation(self):
        st = self.store()
        monthly.gate(st, M_ORDER)
        self.utc = datetime.datetime(2027, 1, 1, 0, 5, tzinfo=datetime.timezone.utc)
        monthly.settle(st, {**M_ORDER, "spent_usd": 1.23})
        self.assertEqual(self.led("2026-12"), {M_ORDER["order_id"]: 1.23}); self.assertEqual(self.led("2027-01"), {})

    def test_80_percent_alert_fires_once_a_month(self):
        os.environ["AIVIS_MONTHLY_PLAN_CAP_USD"] = "10"
        st = self.store()
        for i in range(3):
            monthly.gate(st, {**M_ORDER, "order_id": f"ORD-261208-00000{i}"})
        monthly.gate(st, {**M_ORDER, "order_id": "ORD-261208-000009"})           # 4th: 11.6 > 10, waits; no second alert
        self.assertEqual(len([t for t in self.texts() if "(80%)" in t]), 1)

    def test_other_orders_are_untouched(self):
        os.environ.pop("AIVIS_MONTHLY_PLAN_CAP_USD")
        st = self.store()
        self.assertEqual(monthly.gate(st, {k: v for k, v in M_ORDER.items() if k != "subscription_id"}), "")
        self.assertEqual(monthly.gate(st, AG_ORDER) , "")                         # the agency gate (cap default) lets it pass
        self.assertEqual(self.led(), {})
        self.assertEqual(self.pay_base_runs(), 1)

    def pay_base_runs(self):
        self.intake("base@example.com")
        self.assertEqual(self.pay(next(iter(products.PRODUCTS)), "pol_base1", email="base@example.com")[1]["status"], "paid")
        return len(self.engine_calls)


class Chain(MonthlyBase):
    def fresh(self):
        delivery.GATE, delivery.SETTLE = (lambda store, o: ""), (lambda store, o: None)

    def check_both(self, order):
        st = self.store()
        os.environ.pop("AIVIS_MONTHLY_PLAN_CAP_USD", None)
        os.environ["AIVIS_PACK_DAILY_CAP_USD"] = "0.5"
        self.assertEqual(delivery.GATE(st, M_ORDER), "monthly limit not set")
        self.assertEqual(delivery.GATE(st, AG_ORDER), "daily pack cap reached")
        self.assertEqual(delivery.GATE(st, {k: v for k, v in AG_ORDER.items() if k != "bundle_id"}), "")
        os.environ["AIVIS_MONTHLY_PLAN_CAP_USD"] = "30"
        self.assertEqual(delivery.GATE(st, M_ORDER), "")
        delivery.SETTLE(st, {**M_ORDER, "spent_usd": 1.5})
        self.assertEqual((st.get("monthly_spend/2026-12.json")[0] or {}).get("orders", {}).get(M_ORDER["order_id"]), 1.5)

    def test_monthly_after_agency(self):
        self.fresh(); agency.install(server.alert); monthly.install(server.alert)
        self.check_both(None)
        self.assertEqual(delivery.GATE.tags, ("agency", "monthly"))      # asked in this order: monthly, then agency

    def test_agency_after_monthly(self):
        self.fresh(); monthly.install(server.alert); agency.install(server.alert)
        self.check_both(None)
        self.assertEqual(delivery.GATE.tags, ("monthly", "agency"))

    def test_a_second_install_does_not_wrap_twice(self):
        self.fresh(); monthly.install(server.alert); first = delivery.GATE
        monthly.install(server.alert)
        self.assertIs(delivery.GATE, first)
