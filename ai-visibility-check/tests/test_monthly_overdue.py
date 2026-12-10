"""CR-AVC-FREEMIUM-B2, Part R3: an overdue monthly re-check gets the existing refund task and one alert. It never
refunds, never changes the order, never calls Polar. Injected clock; fake engine; no network."""
import datetime, io, os
from contextlib import redirect_stderr

from monthly_base import MonthlyBase, delivery, monthly, server

D = datetime.datetime
MONDAY = D(2026, 11, 23, 10, 0)


class Overdue(MonthlyBase):
    def make(self, status="queued", paid_at=MONDAY, note="", cap=None):
        """A paid cycle-2 order, with the given status and payment date."""
        self.first_cycle()
        if cap:
            os.environ["AIVIS_MONTHLY_PLAN_CAP_USD"] = cap
        self.mpay("pol_m2", reason="subscription_cycle")
        oid = self.sub_orders()[1]["order_id"]
        self.patch(oid, status=status, status_note=note, paid_at=paid_at.isoformat(timespec="seconds"),
                   created_at=paid_at.isoformat(timespec="seconds"))
        return oid

    def patch(self, oid, **kw):
        o = self.store().get(f"orders/{oid}.json")[0]; o.update(kw); self.store().put(f"orders/{oid}.json", o, overwrite=True)

    def order(self, oid):
        return self.store().get(f"orders/{oid}.json")[0]

    def task(self, oid):
        return self.store().get(f"refund_tasks/{oid}.json")[0]

    def tick(self, when):
        self.clock = when
        return monthly.overdue(self.store(), server.alert)

    def alerts(self, oid):
        return [t for t in self.texts() if t.startswith(f"Order {oid}: the monthly re-check was not delivered")]

    def check_week(self, oid, **kw):
        before = self.order(oid)
        self.assertEqual(self.tick(D(2026, 11, 27, 12, 0)), [])
        self.assertIsNone(self.task(oid)); self.assertEqual(self.alerts(oid), [])
        self.assertEqual(self.tick(D(2026, 11, 30, 9, 0)), [oid])
        t = self.task(oid)
        self.assertEqual((t["reason"], t["state"], t["due_by"]), ("overdue", "open", "2026-11-30"))
        self.assertEqual(self.alerts(oid), [f"Order {oid}: the monthly re-check was not delivered 5 business days after payment. "
                                            "A refund of that payment is due under the refund policy; a refund task is open "
                                            "(due 2026-11-30). Nothing was refunded."])
        self.assertEqual(self.tick(D(2026, 12, 1, 9, 0)), [])                    # a second tick changes nothing
        self.assertEqual(len(self.alerts(oid)), 1)
        after = self.order(oid)
        self.assertEqual((after["status"], after.get("status_note")), (before["status"], before.get("status_note")))
        self.assertNotEqual(after["status"], "refunded")

    def test_21_waiting_on_the_ceiling(self):
        oid = self.make(cap="3")                                # the first run took the ceiling: this month waits
        self.patch(oid, status="queued", status_note="monthly limit reached")
        self.check_week(oid)
        self.patch(oid, status="running")
        delivery.set_status(self.store(), oid, "ready", server.alert)         # it is delivered later: the task closes
        self.assertEqual(self.task(oid)["state"], "closed")

    def test_21_running_and_a_held_projection_and_a_weekend_payment(self):
        self.check_week(self.make("running"))

    def test_21_a_held_projection(self):
        self.check_week(self.make("queued", note="held: the projected cost is over the hold line"))

    def test_21_a_weekend_payment_counts_from_the_next_business_day(self):
        oid = self.make("queued", paid_at=D(2026, 11, 21, 10, 0))              # a Saturday: due Friday 27 Nov
        self.assertEqual(self.tick(D(2026, 11, 26, 23, 0)), [])
        self.assertEqual(self.tick(D(2026, 11, 27, 0, 30)), [oid])
        self.assertEqual(self.task(oid)["due_by"], "2026-11-27")

    def test_21_ready_and_refunded_orders_and_base_orders_never_get_one(self):
        oid = self.make("ready"); oid3 = self.make_second("refunded")
        self.intake_base()
        self.assertEqual(self.tick(D(2026, 12, 20, 9, 0)), [])
        for o in (oid, oid3):
            self.assertIsNone(self.task(o))
        self.assertEqual([o["order_id"] for o in self.orders() if not o.get("subscription_id") and self.task(o["order_id"])], [])
        self.assertEqual([t for t in self.texts() if "not delivered 5 business days" in t], [])

    def make_second(self, status):
        self.mpay("pol_m3", reason="subscription_cycle")
        oid = self.sub_orders()[2]["order_id"]
        self.patch(oid, status=status, paid_at=MONDAY.isoformat(), created_at=MONDAY.isoformat())
        return oid

    def intake_base(self):
        from monthly_base import products
        self.intake()
        self.pay(next(iter(products.PRODUCTS)), "pol_base", email="other@example.com")
        for o in self.orders():
            if not o.get("subscription_id"):
                self.patch(o["order_id"], status="queued", paid=True, paid_at=MONDAY.isoformat(), created_at=MONDAY.isoformat())

    def test_21_runs_with_the_flag_off_and_with_autorun_unset_through_the_maintenance_tick(self):
        oid = self.make("queued", note="monthly limit reached")
        os.environ.pop("AVC_MONTHLY"); os.environ.pop("AIVIS_AUTORUN")
        self.clock = D(2026, 11, 30, 9, 0)
        server.maintenance_tick()
        self.assertEqual(self.task(oid)["reason"], "overdue"); self.assertEqual(len(self.alerts(oid)), 1)
        server.maintenance_tick()
        self.assertEqual(len(self.alerts(oid)), 1)

    def test_a_failed_cycle_order_already_has_a_task_and_gets_no_second_one_or_alert(self):
        oid = self.make("queued")
        delivery.open_refund_task(self.store(), oid, "failed")
        self.patch(oid, status="failed")
        self.assertEqual(self.tick(D(2026, 12, 20, 9, 0)), [])
        self.assertEqual(self.task(oid)["reason"], "failed"); self.assertEqual(self.alerts(oid), [])

    def test_an_unparseable_paid_at_is_skipped_with_one_stderr_line_and_no_alert(self):
        oid = self.make("queued")
        for bad in ("", "not a date", None):
            self.patch(oid, paid_at=bad)
            err = io.StringIO()
            with redirect_stderr(err):
                self.assertEqual(self.tick(D(2026, 12, 20, 9, 0)), [])
            self.assertEqual(err.getvalue().count("unusable paid_at"), 1)
            self.assertIsNone(self.task(oid)); self.assertEqual(self.alerts(oid), [])

    def test_one_broken_order_does_not_stop_the_others(self):
        a = self.make("queued"); self.make_second("queued")
        b = self.sub_orders()[2]["order_id"]
        self.patch(a, paid_at="garbage")
        self.assertEqual(self.tick(D(2026, 12, 20, 9, 0)), [b])

    def test_the_step_never_calls_polar_or_the_engine(self):
        oid = self.make("queued", note="monthly limit reached")
        n = len(self.engine_calls); sent = len(self.sent)
        self.tick(D(2026, 12, 20, 9, 0))
        self.assertEqual(len(self.engine_calls), n)
        self.assertEqual(len(self.sent) - sent, 1)
        self.assertEqual(self.order(oid)["status"], "queued")
