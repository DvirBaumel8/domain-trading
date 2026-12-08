"""Monthly plan, B1: subscription events change the record only; refunds mark that cycle."""
import json, os

from monthly_base import SUB, MonthlyBase, delivery

T1, T2, T3 = "2026-12-01T10:00:00Z", "2026-12-02T10:00:00Z", "2026-12-03T10:00:00Z"


def fields(rec):
    return {k: rec[k] for k in ("status", "cancel_at_period_end", "ends_at", "past_due")}


class Events(MonthlyBase):
    def test_each_event_updates_the_record_only(self):
        self.first_cycle()
        runs, orders = len(self.engine_calls), [o["order_id"] for o in self.orders()]
        self.sub_event("canceled", T1, ends_at="2027-01-08T00:00:00Z")
        self.assertEqual(fields(self.sub()), {"status": "active", "cancel_at_period_end": True, "ends_at": "2027-01-08T00:00:00Z", "past_due": False})
        self.sub_event("uncanceled", T2)
        self.assertEqual(fields(self.sub()), {"status": "active", "cancel_at_period_end": False, "ends_at": "", "past_due": False})
        self.sub_event("past_due", "2026-12-02T12:00:00Z")
        self.assertTrue(self.sub()["past_due"])
        self.sub_event("active", T3)
        self.assertFalse(self.sub()["past_due"])
        self.sub_event("revoked", "2026-12-04T10:00:00Z")
        self.assertEqual(self.sub()["status"], "ended"); self.assertTrue(self.sub()["ended_at"])
        self.assertEqual((len(self.engine_calls), [o["order_id"] for o in self.orders()]), (runs, orders))
        self.assertTrue(all(o["status"] == "ready" for o in self.orders()))

    def test_arrival_order_gives_the_same_final_state(self):
        self.first_cycle()
        self.sub_event("uncanceled", T2)
        self.sub_event("canceled", T1, ends_at="2027-01-08")       # older: never overwrites the newer one
        self.assertFalse(self.sub()["cancel_at_period_end"])
        sub2 = "sub_test_0000000002"
        self.sub_event("canceled", T1, sid=sub2, ends_at="2027-01-08")
        self.sub_event("uncanceled", T2, sid=sub2)
        self.assertEqual(fields(self.sub(sub2)), fields(self.sub()))

    def test_a_replay_changes_nothing(self):
        self.first_cycle()
        self.sub_event("canceled", T1, ends_at="2027-01-08", mid="e1")
        before = self.sub()
        self.assertEqual(self.sub_event("canceled", T1, ends_at="2027-01-08", mid="e2")[0], 200)
        self.assertEqual(self.sub(), before)
        self.assertEqual(self.sub_event("canceled", T1, ends_at="2027-01-08", mid="e1")[1], {"status": "duplicate"})

    def test_an_event_without_a_record_creates_a_minimal_one_that_a_payment_later_fills(self):
        self.sub_event("canceled", T1, ends_at="2027-01-08")
        rec = self.sub()
        self.assertEqual((rec["profile"], rec["cycles"], rec["cancel_at_period_end"]), ({}, [], True))
        self.first_cycle()
        after = self.sub()
        self.assertEqual(after["token"], rec["token"]); self.assertTrue(after["cancel_at_period_end"])
        self.assertEqual(len(after["cycles"]), 1); self.assertEqual(after["profile"]["business"], "DrainMaster")

    def test_unusable_ids_are_ignored(self):
        for bad in ("../x", "", None, 5, "a b"):
            body = json.dumps({"type": "subscription.canceled", "data": {"id": bad}}).encode()
            self.assertEqual(self.hook(body, f"bad-{bad}")[1], {"status": "ignored"})
        self.assertEqual(self.files("subscriptions"), [])

    def test_a_payment_after_revoked_still_runs_and_says_so(self):
        self.first_cycle()
        self.sub_event("revoked", T3)
        code, res = self.hook(self.mbody("pol_m2", reason="subscription_cycle"), "evt-m2")
        self.assertEqual(res["status"], "paid"); self.assertEqual(len(self.engine_calls), 2)
        self.assertTrue(any("arrived after the subscription ended" in t for t in self.texts()))

    def test_event_payloads_are_kept_for_retry_only_with_the_flag(self):
        self.sub_event("canceled", T1, mid="kept")
        os.environ["AVC_MONTHLY"] = "0"
        body = json.dumps({"type": "subscription.canceled", "data": {"id": SUB}}).encode()
        self.assertEqual(self.hook(body, "off-1")[1], {"status": "ignored"})


class Refunds(MonthlyBase):
    def refund_of(self, ref, mid=None):
        return self.refund(ref, mid)

    def test_refund_marks_that_cycle_and_keeps_the_subscription(self):
        first = self.first_cycle()
        self.hook(self.mbody("pol_m2", reason="subscription_cycle"), "evt-m2")
        o2 = self.sub_orders()[1]
        tok = o2["token"]
        self.assertEqual(self.get("/r/" + tok)[0], 200)
        code, res = self.refund_of("pol_m2")
        self.assertEqual((code, res["status"], res["order_id"]), (200, "refunded", o2["order_id"]))
        got = self.store().get(f"orders/{o2['order_id']}.json")[0]
        self.assertEqual(got["status"], "refunded")
        self.assertEqual(self.store().get(f"orders/{first}.json")[0]["status"], "ready")
        self.assertEqual([c["state"] for c in self.sub()["cycles"]], ["paid", "refunded"])
        self.assertEqual(self.sub()["status"], "active")
        self.assertIn("refunded", self.get("/r/" + tok)[1]); self.assertNotIn("REPORT", self.get("/r/" + tok)[1])
        self.assertEqual(len([t for t in self.texts() if f"Order {o2['order_id']}: refunded" in t]), 1)
        self.refund_of("pol_m2", "again")                                   # replay: nothing changes, no second alert
        self.assertEqual(len([t for t in self.texts() if f"Order {o2['order_id']}: refunded" in t]), 1)
        self.assertEqual(delivery.set_status(self.store(), o2["order_id"], "queued", lambda m: None)["status"], "refunded")
        self.assertEqual(len(self.engine_calls), 2)

    def test_refund_before_the_order_exists_blocks_a_later_intake(self):
        self.mpay("pol_early")
        self.assertEqual(self.refund_of("pol_early")[1]["order_id"], "")
        self.assertEqual(self.store().get("purchases/pol_early.json")[0]["status"], "refunded")
        self.intake()
        self.assertEqual(self.engine_calls, []); self.assertFalse(any(o.get("paid") for o in self.orders()))
        self.assertEqual(self.refund_of("pol_early", "again")[1], {"status": "duplicate"})

    def test_a_base_order_refund_still_works(self):
        import products
        pid = next(iter(products.PRODUCTS))
        self.intake("base@example.com")
        oid = self.pay(pid, "pol_base", email="base@example.com")[1]["order_id"]
        self.assertEqual(self.refund("pol_base")[1], {"status": "refunded", "order_id": oid})
        self.assertEqual(self.store().get(f"orders/{oid}.json")[0]["status"], "refunded")

    def test_delivery_refund_base_order_skips_a_subscription_order(self):
        self.first_cycle()
        self.assertEqual(delivery.refund_base_order(self.store(), "pol_m1"), "")
