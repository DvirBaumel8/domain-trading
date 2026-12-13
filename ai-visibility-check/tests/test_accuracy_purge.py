"""R1 accuracy audit, part 2: the retention purge (site/accuracy_purge.py). An unpaid R1 intake older than 30 days and a delivered
R1 order older than 12 months after delivery are deleted with everything that holds the typed facts; the purchase record stays;
no other record is touched; nothing happens with the flag off. The clock is injected."""
import datetime
import json
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_accuracy_intake import EMAIL, facts_body  # noqa: E402
from test_accuracy_payment import PayBase  # noqa: E402
import accuracy_purge  # noqa: E402
import delivery  # noqa: E402
import server  # noqa: E402

NOW = datetime.datetime(2027, 6, 1, 12, 0)
D = datetime.timedelta
SECRETS = ("(512) 555-0142", "555-0142", "123 Main Street", "78701", EMAIL, "owner.one@example.test")


def iso(t):
    return t.isoformat(timespec="seconds")


class Purge(PayBase):
    def age(self, oid, **fields):
        o = self.order(oid)
        o.update(fields)
        self.store().put(f"orders/{oid}.json", o, overwrite=True)

    def tree(self):
        return {p: t for p, t in self.tree_text()}

    def leaks(self):
        return [(p, s) for p, t in self.tree_text() for s in SECRETS if s in t]

    def unpaid(self, days, email=EMAIL, **kw):
        oid = self.intake(email=email, **kw)
        self.age(oid, created_at=iso(NOW - D(days=days)))
        return oid

    def delivered(self, days, ref, email=EMAIL):
        oid = self.intake(email=email)
        self.pay(ref, email=email)
        self.assertEqual(self.order(oid)["status"], "ready")
        self.age(oid, status_at=iso(NOW - D(days=days)))
        self.store().put_text(f"answers/{oid}.json", json.dumps([{"text": "kept answer for 123 Main Street"}]))
        return oid

    def test_unpaid_31_days_deleted_and_29_kept(self):
        old = self.unpaid(31, email="old@example.test")
        new = self.unpaid(29, email="new@example.test")
        o = self.order(old)
        tok = o["token"]
        ek = server.email_key("old@example.test")
        self.assertTrue(self.store().get(f"tokens/{delivery._tkey(tok)}.json")[0])
        self.assertTrue(self.store().get(f"index/{ek}.json")[0])
        gone = accuracy_purge.purge(self.store(), now=NOW)
        self.assertEqual(gone, [old])
        self.assertIsNone(self.order(old))
        self.assertIsNone(self.store().get(f"tokens/{delivery._tkey(tok)}.json")[0])
        self.assertIsNone(self.store().get(f"index/{ek}.json")[0])
        self.assertIsNotNone(self.order(new))
        self.assertTrue(self.store().get(f"index/{server.email_key('new@example.test')}.json")[0])
        self.assertEqual(delivery.order_for_token(self.store(), tok), (None, None))
        self.assertEqual(accuracy_purge.purge(self.store(), now=NOW), [])

    def test_the_intake_ref_goes_with_an_unpaid_intake(self):
        res = json.loads(self.post(facts_body(paid_ref="pol_typed-1"))[2])
        oid = res["order_id"]
        self.assertEqual(self.store().get("intake_refs/pol_typed-1.json")[0], {"order_id": oid})
        self.age(oid, created_at=iso(NOW - D(days=40)))
        accuracy_purge.purge(self.store(), now=NOW)
        self.assertIsNone(self.store().get("intake_refs/pol_typed-1.json")[0])

    def test_an_intake_ref_of_another_order_stays(self):
        a = json.loads(self.post(facts_body(paid_ref="pol_shared"))[2])["order_id"]
        self.store().put("intake_refs/pol_shared.json", {"order_id": "ORD-261201-aaaaaa"}, overwrite=True)
        self.age(a, created_at=iso(NOW - D(days=40)))
        accuracy_purge.purge(self.store(), now=NOW)
        self.assertEqual(self.store().get("intake_refs/pol_shared.json")[0], {"order_id": "ORD-261201-aaaaaa"})

    def test_the_email_index_keeps_the_other_intakes_of_the_same_email(self):
        a = self.unpaid(40)
        b = self.unpaid(5)
        ek = server.email_key(EMAIL)
        self.assertEqual(self.store().get(f"index/{ek}.json")[0]["order_ids"], [a, b])
        accuracy_purge.purge(self.store(), now=NOW)
        self.assertEqual(self.store().get(f"index/{ek}.json")[0]["order_ids"], [b])
        self.assertIsNotNone(self.order(b))

    def test_delivered_12_months_and_a_day_deleted_and_11_months_kept(self):
        old = self.delivered(366, "pol_old", email="old@example.test")
        new = self.delivered(335, "pol_new", email="new@example.test")
        self.assertTrue(self.store().list_prefix(f"reports/{old}"))
        tok = self.order(old)["token"]
        gone = accuracy_purge.purge(self.store(), now=NOW)
        self.assertEqual(gone, [old])
        self.assertIsNone(self.order(old))
        self.assertEqual(self.store().list_prefix(f"reports/{old}"), [])
        self.assertIsNone(self.store().get_text(f"answers/{old}.json"))
        self.assertEqual(delivery.order_for_token(self.store(), tok), (None, None))
        self.assertIsNone(self.store().get(f"index/{server.email_key('old@example.test')}.json")[0])
        self.assertIsNotNone(self.order(new))
        self.assertTrue(self.store().list_prefix(f"reports/{new}"))
        self.assertTrue(self.store().get_text(f"answers/{new}.json"))
        self.assertEqual(self.store().get("purchases/pol_old.json")[0]["order_id"], old)       # the purchase record stays
        self.assertTrue(self.store().get("consumed/pol_old.json")[0])

    def test_after_a_purge_no_phone_street_zip_or_email_string_remains_under_any_store_path(self):
        self.delivered(400, "pol_a")
        self.unpaid(60, email="unpaid.owner@example.test")
        self.assertTrue(self.leaks())                                       # the strings are there before
        self.assertEqual(len(accuracy_purge.purge(self.store(), now=NOW)), 2)
        self.assertEqual(self.leaks(), [])
        for _, text in self.tree_text():
            self.assertNotIn("unpaid.owner@example.test", text)
            self.assertNotIn("Maple Leaf Dental", text)

    def test_other_records_are_untouched(self):
        base = server.new_order({"business": "DrainMaster", "city": "Columbus, OH", "niche": "plumber", "email": "b@example.test"},
                                {"business": "DrainMaster", "city": "Columbus, OH", "niche": "plumber", "email": "b@example.test",
                                 "website": "", "consent": True})[0]
        self.age(base, created_at=iso(NOW - D(days=900)), status="ready", status_at=iso(NOW - D(days=900)))
        for path, obj in (("reservations/r1.json", {"id": "r1"}), ("events/e1.json", {"status": "done"}),
                          ("subscriptions/s1.json", {"id": "s1"}), ("bundles/b1.json", {"id": "b1"})):
            self.store().put(path, obj)
        self.store().put_text(f"reports/{base}/report.html", "<p>base report</p>")
        paid_r1 = self.delivered(10, "pol_young")                            # a young delivered R1 order
        queued = self.intake(email="q@example.test")                         # paid but not delivered: never purged
        self.age(queued, paid=True, paid_ref="pol_q", status="queued", created_at=iso(NOW - D(days=900)))
        refunded = self.intake(email="r@example.test")
        self.age(refunded, paid=True, status="refunded", status_at=iso(NOW - D(days=900)), created_at=iso(NOW - D(days=900)))
        before = self.tree()
        gone = accuracy_purge.purge(self.store(), now=NOW)
        self.assertEqual(gone, [])
        self.assertEqual(self.tree(), before)
        self.assertIsNotNone(self.order(paid_r1))

    def test_with_the_flag_off_it_does_nothing(self):
        self.unpaid(400)
        self.delivered(900, "pol_z", email="z@example.test")
        before = self.tree()
        for flag in (None, "0"):
            os.environ.pop("AVC_ACCURACY", None)
            if flag:
                os.environ["AVC_ACCURACY"] = flag
            self.assertEqual(accuracy_purge.purge(self.store(), now=NOW), [])
            self.assertEqual(self.tree(), before)

    def test_a_deletion_on_request_uses_the_same_function(self):
        oid = self.delivered(1, "pol_req")
        n = accuracy_purge.delete_order(self.store(), self.order(oid))
        self.assertGreaterEqual(n, 6)
        self.assertEqual(self.leaks(), [])
        self.assertEqual(accuracy_purge.delete_order(self.store(), {"order_id": "ORD-261201-aaaaaa", "order_type": "base"}), 0)

    def test_the_clock_can_be_a_function_and_defaults_to_now(self):
        oid = self.unpaid(31)
        self.assertEqual(accuracy_purge.purge(self.store(), now=lambda: NOW), [oid])
        old = self.intake(email="ancient@example.test")
        self.age(old, created_at="2000-01-01T00:00:00")
        self.assertEqual(accuracy_purge.purge(self.store()), [old])

    def test_a_bad_record_never_stops_the_rest(self):
        a = self.unpaid(40, email="a@example.test")
        self.store().put("orders/ORD-261201-bbbbbb.json", {"order_id": "ORD-261201-bbbbbb", "order_type": "accuracy",
                                                           "paid": False, "created_at": "garbage"})
        b = self.unpaid(40, email="b@example.test")
        self.assertEqual(sorted(accuracy_purge.purge(self.store(), now=NOW)), sorted([a, b]))

    def test_the_maintenance_tick_runs_the_purge_step_only_with_the_flag_on(self):
        oid = self.intake(email="tick@example.test")
        self.age(oid, created_at="2000-01-01T00:00:00")
        os.environ.pop("AVC_ACCURACY")
        server.maintenance_tick()
        self.assertIsNotNone(self.order(oid))
        os.environ["AVC_ACCURACY"] = "1"
        server.maintenance_tick()
        self.assertIsNone(self.order(oid))

    def test_a_failing_purge_step_does_not_stop_the_tick(self):
        with mock.patch.object(accuracy_purge, "purge", side_effect=RuntimeError("boom")):
            with mock.patch.object(server.track, "snapshot") as snap:
                server.maintenance_tick()
        snap.assert_called()


if __name__ == "__main__":
    unittest.main()
