"""R1 accuracy audit, part 2: the Polar webhook for the R1 product, the product-type match, the payment rules of D8 and the
dispatch of delivery.run_job for an accuracy order (its own cap, hold and build). No network, no real AI call: the paid
engines are replaced by priced fake providers that answer from a golden set."""
import json
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_accuracy_intake import EMAIL, GOLDEN, PID, AccBase, facts_body, http  # noqa: E402
import delivery  # noqa: E402
import products  # noqa: E402
import server  # noqa: E402
from aivis.accuracy import job as ajob  # noqa: E402
from aivis.accuracy.scripted import ScriptedAccuracyProvider  # noqa: E402
from aivis.providers.base import ProviderError  # noqa: E402

BASE_PID = next(k for k, v in products.PRODUCTS.items() if v["type"] == "base")
ENGINES = ("openai", "claude", "gemini")


class FakePaid(ScriptedAccuracyProvider):
    paid = True

    def __init__(self, engine, script, citations=None, fail=()):
        super().__init__(engine, script, citations)
        self.fail, self.n = set(fail), 0

    def ask(self, prompt, city="", run=0):
        self.n += 1
        a = super().ask(prompt, city, run)
        if self.calls[-1][0] in self.fail:
            raise ProviderError("fake outage", reason="http_error")
        a.usage = {"input_tokens": 100, "output_tokens": 50, "searches": 0, "cost_usd": self.est_cost_per_call, "measured": True}
        return a


def golden(name="cln-01"):
    with open(os.path.join(GOLDEN, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


class PayBase(AccBase):
    def setUp(self):
        super().setUp()
        self.fail = {}
        self.provs = []
        g = golden()

        def build(cap):
            made = {e: FakePaid(e, g["answers"][e], g["citations"].get(e), self.fail.get(e, ())) for e in ENGINES}
            self.provs.append(made)
            return made, None
        p = mock.patch.object(ajob, "build_real_providers", build)
        p.start()
        self.addCleanup(p.stop)
        p = mock.patch("aivis.jobs.hold_message", side_effect=AssertionError("the base hold_message is not for R1"))
        p.start()
        self.addCleanup(p.stop)
        p = mock.patch("aivis.jobs.build_report", side_effect=AssertionError("the base build is not for R1"))
        p.start()
        self.addCleanup(p.stop)

    def calls(self):
        return sum(p.n for made in self.provs for p in made.values())

    def purchase(self, ref):
        return self.store().get(f"purchases/{ref}.json")[0]

    def alerts_with(self, *words):
        return [t for t in self.texts() if all(w in t for w in words)]


class ListPrice(PayBase):
    def test_a_payment_at_list_price_runs_and_delivers(self):
        oid = self.intake()
        code, res = self.pay("pol_r1")
        self.assertEqual((code, res), (200, {"status": "paid", "order_id": oid}))
        o = self.order(oid)
        self.assertEqual((o["status"], o["paid"], o["paid_ref"], o["attempts"]), ("ready", True, "pol_r1", 1))
        self.assertAlmostEqual(o["spent_usd"], 0.578, delta=0.001)
        self.assertEqual(self.calls(), 12)
        for name in ("report.html", "answers.json", "order-log.json", "accuracy.json"):
            self.assertTrue(self.store().get_text(f"reports/{oid}/{name}"), name)
        self.assertIsNone(self.store().get_text(f"answers/{oid}.json"))              # the kept answers go once it is ready
        rec = self.purchase("pol_r1")
        self.assertEqual((rec["type"], rec["status"], rec["order_id"], rec["product_id"]), ("accuracy", "ok", oid, PID))
        status, _, report = http("GET", "/r/" + o["token"])
        self.assertEqual(status, 200)
        self.assertIn(b"AI Accuracy Audit", report)
        self.assertNotIn(b"<div class='page'>", report)
        self.assertEqual(report.count(b"/r/" + o["token"].encode() + b".pdf"), 1)

    def test_payment_before_the_intake_waits_and_the_intake_then_runs_it(self):
        code, res = self.pay("pol_r2")
        self.assertEqual(res, {"status": "unmatched"})
        self.assertEqual(self.calls(), 0)
        oid = self.intake()
        o = self.order(oid)
        self.assertEqual((o["status"], o["paid"], o["paid_ref"]), ("ready", True, "pol_r2"))
        self.assertEqual(self.calls(), 12)
        self.assertEqual(self.purchase("pol_r2")["order_id"], oid)

    def test_a_replay_is_a_no_op(self):
        oid = self.intake()
        self.pay("pol_r1")
        n = self.calls()
        self.assertEqual(self.pay("pol_r1")[1], {"status": "duplicate"})             # same webhook id
        self.assertEqual(self.pay("pol_r1", mid="another-delivery")[1], {"status": "duplicate"})
        self.assertEqual((self.calls(), self.order(oid)["attempts"], len(self.orders())), (n, 1, 1))

    def test_a_typed_payment_reference_and_metadata_match_an_r1_intake(self):
        a = self.intake(email="a.one@example.test")
        b = self.intake(email="b.two@example.test")
        code, res = self.pay("pol_x", email="someone.else@example.test", extra={"metadata": {"order_id": b}})
        self.assertEqual(res["order_id"], b)
        self.assertEqual((self.order(a)["paid"], self.order(b)["paid"]), (False, True))


class WrongPayments(PayBase):
    CASES = (("amount 0", {"amount": 0}), ("50% discount", {"amount": 1950}), ("amount missing", {"amount": None}),
             ("one cent short", {"amount": 3899}), ("not a purchase", {"reason": "subscription_cycle"}),
             ("reason missing", {"reason": None}))

    def assert_held(self, ref, oid_expected_unpaid):
        rec = self.purchase(ref)
        self.assertEqual((rec["type"], rec["status"], rec["email_key"], rec["order_id"]), ("accuracy", "held", "", ""))
        alerts = self.alerts_with("needs manual review", ref)
        self.assertEqual(len(alerts), 1, self.texts())
        self.assertIn("Product type accuracy; nothing was run, no order was marked paid", alerts[0])
        self.assertFalse(any(o.get("paid") for o in self.orders()))
        self.assertEqual(self.calls(), 0)
        self.assertNotIn("status", self.order(oid_expected_unpaid))

    def test_each_wrong_payment_is_held_with_one_alert_and_nothing_runs(self):
        for i, (name, kw) in enumerate(self.CASES):
            ref = f"pol_bad{i}"
            oid = self.intake(email=f"buyer{i}@example.test")
            code, res = self.pay(ref, email=f"buyer{i}@example.test", **kw)
            self.assertEqual((code, res), (200, {"status": "held"}), name)
            self.assert_held(ref, oid)
            self.assertEqual(self.pay(ref, mid="again")[1], {"status": "duplicate"}, name)       # a replay adds no second alert
            self.assertEqual(len(self.alerts_with("needs manual review", ref)), 1, name)

    def test_no_later_intake_matches_a_held_payment(self):
        for i, (name, kw) in enumerate(self.CASES):
            ref, email = f"pol_late{i}", f"late{i}@example.test"
            self.pay(ref, email=email, **kw)
            oid = self.intake(email=email)                                        # same email, after the payment
            self.assertFalse(self.order(oid)["paid"], name)
            server.new_order(dict(facts_body(email=email), paid_ref=ref), {"business": "Maple Leaf Dental", "city": "Austin, TX",
                             "niche": "dentist", "email": email, "website": ""}, accuracy=None)    # a typed reference of a base intake
            self.assertEqual(self.purchase(ref)["order_id"], "", name)
            self.assertFalse(any(o.get("paid") for o in self.orders()), name)
        self.assertEqual(self.calls(), 0)

    def test_an_r1_intake_with_a_typed_reference_of_a_held_payment_stays_unpaid(self):
        self.pay("pol_h", amount=0)
        res = json.loads(self.post(facts_body(paid_ref="pol_h"))[2])
        self.assertFalse(self.order(res["order_id"])["paid"])
        self.assertEqual(self.calls(), 0)


class ProductTypeMatch(PayBase):
    def test_a_149_payment_and_an_r1_intake_never_match_in_either_order(self):
        # intake first
        oid = self.intake()
        code, res = self.pay("pol_base1", pid=BASE_PID, amount=14900)
        self.assertEqual(res, {"status": "unmatched"})
        self.assertFalse(self.order(oid)["paid"])
        self.assertEqual(self.purchase("pol_base1")["order_id"], "")
        # payment first
        self.pay("pol_base2", pid=BASE_PID, amount=14900, email="two@example.test")
        oid2 = self.intake(email="two@example.test")
        self.assertFalse(self.order(oid2)["paid"])
        self.assertEqual(self.purchase("pol_base2")["order_id"], "")
        self.assertEqual(self.calls(), 0)

    def test_an_r1_payment_and_a_base_intake_never_match_in_either_order(self):
        base = lambda email: server.new_order({"business": "DrainMaster", "city": "Columbus, OH", "niche": "plumber", "email": email},
                                              {"business": "DrainMaster", "city": "Columbus, OH", "niche": "plumber", "email": email,
                                               "website": "", "consent": True})[0]
        boid = base(EMAIL)                                                         # intake first
        self.assertEqual(self.pay("pol_r1a")[1], {"status": "unmatched"})
        self.assertFalse(self.order(boid)["paid"])
        self.pay("pol_r1b", email="three@example.test")                           # payment first
        boid2 = base("three@example.test")
        self.assertFalse(self.order(boid2)["paid"])
        self.assertEqual((self.purchase("pol_r1a")["order_id"], self.purchase("pol_r1b")["order_id"]), ("", ""))
        self.assertEqual(self.order(boid)["order_type"], "base")
        self.assertEqual(self.calls(), 0)

    def test_metadata_and_typed_reference_cannot_cross_the_types(self):
        boid = server.new_order({"business": "DrainMaster", "city": "Columbus, OH", "niche": "plumber", "email": "x@example.test"},
                                {"business": "DrainMaster", "city": "Columbus, OH", "niche": "plumber", "email": "x@example.test",
                                 "website": "", "consent": True})[0]
        self.pay("pol_meta", email="y@example.test", extra={"metadata": {"order_id": boid}})
        self.assertFalse(self.order(boid)["paid"])
        self.assertEqual(self.purchase("pol_meta")["order_id"], "")
        self.assertTrue(self.alerts_with("UNMATCHED Polar payment pol_meta", "order type does not match"))
        oid = self.intake(email="z@example.test")
        self.pay("pol_meta2", pid=BASE_PID, amount=14900, email="q@example.test", extra={"metadata": {"order_id": oid}})
        self.assertFalse(self.order(oid)["paid"])

    def test_two_r1_intakes_with_one_email_and_one_payment_follow_the_several_intakes_rule(self):
        a, b = self.intake(), self.intake()
        code, res = self.pay("pol_two")
        self.assertEqual(res, {"status": "unmatched"})
        self.assertTrue(self.alerts_with("several intakes share this email"))
        self.assertFalse(self.order(a)["paid"] or self.order(b)["paid"])
        self.assertEqual(self.calls(), 0)

    def test_base_matching_is_unchanged_by_the_new_check(self):
        oid = server.new_order({"business": "DrainMaster", "city": "Columbus, OH", "niche": "plumber", "email": EMAIL},
                               {"business": "DrainMaster", "city": "Columbus, OH", "niche": "plumber", "email": EMAIL,
                                "website": "", "consent": True})[0]
        with mock.patch("aivis.jobs.build_report", return_value={"report.html": "<p>r</p>", "answers.json": "[]",
                                                                 "order-log.json": "{}", "spent_usd": 0.5}):
            code, res = self.pay("pol_b", pid=BASE_PID, amount=14900)
        self.assertEqual(res, {"status": "paid", "order_id": oid})
        self.assertEqual(self.order(oid)["status"], "ready")


class UnknownProducts(PayBase):
    def test_an_unknown_id_alerts_as_today(self):
        oid = self.intake()
        code, res = self.pay("pol_u", pid="11111111-2222-4333-8444-555555555555")
        self.assertEqual(res, {"status": "unknown_product"})
        self.assertEqual(len(self.alerts_with("UNKNOWN Polar product", "pol_u")), 1)
        self.assertFalse(self.order(oid)["paid"])
        self.assertEqual(self.calls(), 0)

    def test_an_invalid_or_clashing_product_setting_is_ignored(self):
        for bad in ("", "not-a-uuid", BASE_PID, PID.upper() + "x"):
            os.environ["AIVIS_ACCURACY_PRODUCT"] = bad
            self.assertIsNone(products.accuracy_info(PID), bad)
        os.environ["AIVIS_ACCURACY_PRODUCT"] = PID.upper()
        self.assertIsNotNone(products.accuracy_info(PID))
        self.assertEqual(products.accuracy_info(PID)["price_usd"], 39)
        self.assertEqual(products.ACCURACY_PRICE_USD, 39)


class FlagOffPayment(PayBase):
    flag = None

    def test_with_the_flag_off_an_r1_payment_is_an_unknown_product(self):
        for flag in (None, "0"):
            os.environ.pop("AVC_ACCURACY", None)
            if flag:
                os.environ["AVC_ACCURACY"] = flag
            ref = f"pol_off{flag}"
            code, res = self.pay(ref, email=f"off{flag}@example.test")
            self.assertEqual(res, {"status": "unknown_product"})
            self.assertEqual(len(self.alerts_with("UNKNOWN Polar product", ref)), 1)
            self.assertEqual(self.purchase(ref)["type"], "unknown")
        self.assertEqual(self.calls(), 0)
        self.assertEqual([o for o in self.orders() if o.get("paid")], [])

    def test_an_order_paid_before_the_flag_went_off_still_finishes(self):
        os.environ["AVC_ACCURACY"] = "1"
        oid = self.intake()
        os.environ["AIVIS_AUTORUN"] = "1"
        o = self.order(oid)
        o.update(paid=True, paid_ref="pol_p", paid_at="2026-12-14T10:00:00")
        self.store().put(f"orders/{oid}.json", o, overwrite=True)
        del os.environ["AVC_ACCURACY"]
        delivery.on_paid(self.store(), oid, server.alert)
        self.assertEqual(self.order(oid)["status"], "ready")


class Dispatch(PayBase):
    def test_r1_uses_its_own_cap_and_never_the_order_cap(self):
        for order_cap in ("0.01", "0.5", "99", "garbage"):
            os.environ["AIVIS_ORDER_CAP_USD"] = order_cap
            email = f"cap{order_cap}@example.test"
            oid = self.intake(email=email)
            self.pay("pol_" + order_cap, email=email)
            o = self.order(oid)
            self.assertEqual(o["status"], "ready", order_cap)
            self.assertAlmostEqual(o["spent_usd"], 0.578, delta=0.001)

    def test_the_r1_cap_changes_the_r1_result_only(self):
        os.environ["AIVIS_ACCURACY_CAP_USD"] = "1.0"
        oid = self.intake()
        self.pay("pol_c1")
        o = self.order(oid)
        self.assertEqual((o["status"], o.get("spent_usd", 0)), ("queued", 0))
        self.assertTrue(o["status_note"].startswith("held: projected $1.03 is over 85% of the $1.00 cap"))
        self.assertIn("AIVIS_ACCURACY_CAP_USD", o["status_note"])
        self.assertNotIn("AIVIS_ORDER_CAP_USD", o["status_note"])
        self.assertEqual(self.calls(), 0)
        self.assertEqual(len(self.alerts_with("held:", oid)), 1)
        server.maintenance_tick()                                                   # still held: no call, no new alert
        self.assertEqual((self.calls(), len(self.alerts_with("held:", oid))), (0, 1))
        os.environ["AIVIS_ACCURACY_CAP_USD"] = "2.5"                                  # released by raising the cap
        server.maintenance_tick()
        self.assertEqual((self.order(oid)["status"], self.calls()), ("ready", 12))

    def test_an_unset_or_invalid_cap_holds_with_zero_calls_and_one_alert(self):
        for i, bad in enumerate((None, "", "abc", "0", "-3", "nan")):
            if bad is None:
                os.environ.pop("AIVIS_ACCURACY_CAP_USD", None)
            else:
                os.environ["AIVIS_ACCURACY_CAP_USD"] = bad
            email = f"nocap{i}@example.test"
            oid = self.intake(email=email)
            self.pay(f"pol_nc{i}", email=email)
            o = self.order(oid)
            self.assertEqual(o["status"], "queued", bad)
            self.assertTrue(o["status_note"].startswith("held: AIVIS_ACCURACY_CAP_USD is not set to a number above 0"), bad)
            self.assertEqual(self.calls(), 0, bad)
            self.assertEqual(len(self.alerts_with("held:", oid)), 1, bad)
        os.environ["AIVIS_ACCURACY_CAP_USD"] = "2.5"
        server.maintenance_tick()
        self.assertTrue(all(o["status"] == "ready" for o in self.orders()))

    def test_the_order_cap_alone_is_never_a_substitute_for_the_r1_cap(self):
        os.environ.pop("AIVIS_ACCURACY_CAP_USD")
        os.environ["AIVIS_ORDER_CAP_USD"] = "50"
        oid = self.intake()
        self.pay("pol_sub")
        self.assertEqual((self.order(oid)["status"], self.calls()), ("queued", 0))

    def test_a_base_order_does_not_read_the_r1_cap(self):
        def run(r1_cap):
            os.environ["AIVIS_ACCURACY_CAP_USD"] = r1_cap
            self.tmp = __import__("tempfile").mkdtemp()
            server.LOCAL_ORDERS = self.tmp
            calls = []
            fake = lambda order_dict, cap, roster_fn=None, providers=None, **kw: (calls.append(cap) or {
                "report.html": "<p>R</p>", "answers.json": "[]", "order-log.json": "{}", "spent_usd": 0.5})
            oid = server.new_order({"business": "DrainMaster", "city": "Columbus, OH", "niche": "plumber", "email": EMAIL},
                                   {"business": "DrainMaster", "city": "Columbus, OH", "niche": "plumber", "email": EMAIL,
                                    "website": "", "consent": True})[0]
            with mock.patch("aivis.jobs.build_report", fake):
                self.pay("pol_base", pid=BASE_PID, amount=14900)
            o = self.order(oid)
            files = {n: self.store().get_text(f"reports/{oid}/{n}") for n in ("report.html", "answers.json", "order-log.json")}
            return calls, {k: o[k] for k in ("status", "spent_usd", "attempts", "order_type", "paid")}, files
        self.assertEqual(run("0.01"), run("9"))
        self.assertEqual(run("garbage"), run("2.5"))


class PartialAndFailed(PayBase):
    def test_two_usable_assistants_make_a_partial_report_after_the_second_attempt(self):
        self.fail = {"claude": ("q2", "q3")}
        oid = self.intake()
        self.pay("pol_pa")
        o = self.order(oid)
        self.assertEqual((o["status"], o["attempts"], o["partial"], o["partial_reason"]), ("ready", 2, True, "engine_unavailable"))
        self.assertIn("Partial report: Claude could not answer after we retried", o["partial_note"])
        self.assertEqual(len(self.alerts_with("PARTIAL, engine_unavailable", oid)), 1)
        self.assertEqual(len(self.alerts_with("failed", oid, "retrying")), 1)
        first, second = self.provs
        self.assertEqual(sum(p.n for p in second.values()), 2)                          # only Claude's 2 missing questions
        page = delivery.status_page(self.store(), o["token"])
        self.assertIn("This is a partial report.", page)
        self.assertFalse(self.store().get(f"refund_tasks/{oid}.json")[0])

    def test_one_usable_assistant_fails_for_good_and_opens_the_refund_task(self):
        self.fail = {"claude": ("q2", "q3"), "gemini": ("q2", "q3")}
        oid = self.intake()
        self.pay("pol_fa")
        o = self.order(oid)
        self.assertEqual((o["status"], o["attempts"], o["retrying"]), ("failed", 2, False))
        self.assertTrue(o["refund_task_open"])
        self.assertEqual(self.store().get(f"refund_tasks/{oid}.json")[0]["reason"], "failed")
        self.assertFalse(self.store().get_text(f"reports/{oid}/report.html"))


class Retention(PayBase):
    def test_a_test_script_never_runs_outside_test_mode(self):
        oid = self.intake()
        o = self.order(oid)
        o.update(paid=True, paid_ref="pol_t", test_script={"answers": {}})
        self.store().put(f"orders/{oid}.json", o, overwrite=True)
        delivery.run_job(self.store(), oid, server.alert)
        self.assertEqual(self.order(oid)["status"], "failed")
        self.assertIn("test order outside test mode", self.order(oid)["status_note"] if "status_note" in self.order(oid) else
                      " ".join(self.texts()))
        self.assertEqual(self.calls(), 0)


if __name__ == "__main__":
    unittest.main()
