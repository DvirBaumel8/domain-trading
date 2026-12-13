"""CR-AVC-FREEMIUM-B2, Part L: AVC_MONTHLY only gates new sign-ups and display. A subscription that exists is always
served. Acceptance 1 to 9 and the byte-identical pin against the merge base (tests/fixtures/monthly_b2_pin.json, made
from the code of the merge base with the flag unset; "/", "/more.html" and "/assets/config.js" re-recorded by the Polar
compliance CR, 12 Dec 2026: dated sample captions, no add-on checkout). The 13 Dec 2026 D3 removal re-recorded the pages that lost the "For agencies" link or an agency sentence (and the sitemap and llms.txt),
from this code with the flag unset, and deleted the two agency page pins. B1's own flag-off pins that Part L changed are in test_monthly_off.py."""
import hashlib, inspect, json, os, re
from unittest import mock

from monthly_base import BUYER, ORDER, SUB, SUB2, MonthlyBase, monthly, products, server

HERE = os.path.dirname(os.path.abspath(__file__))
PIN = json.load(open(os.path.join(HERE, "fixtures", "monthly_b2_pin.json")))


def sha(b):
    return hashlib.sha256(re.sub(rb"127\.0\.0\.1:\d+", b"HOST", b)).hexdigest()


class Flow(MonthlyBase):
    def intake_with(self, competitors, email=BUYER):
        return server.new_order(dict(ORDER, email=email, competitors=competitors),
                                dict(ORDER, email=email, consent=True, competitors=competitors))

    def cycle2(self):
        self.assertEqual(self.mpay("pol_m2", reason="subscription_cycle")[1]["status"], "paid")

    def off(self):
        os.environ.pop("AVC_MONTHLY")

    def page(self):
        return self.call("GET", f"/sub/{self.sub()['token']}")


class CyclesAfterTheFlagIsOff(Flow):
    def test_01_a_renewal_is_served_once_with_the_flag_off(self):
        self.intake_with("A Dental, B Dental")
        self.assertEqual(self.mpay("pol_m1")[1]["status"], "paid"); self.cycle2()
        self.off()
        n = len(self.engine_calls)
        code, res = self.mpay("pol_m3", reason="subscription_cycle")
        self.assertEqual((code, res["status"]), (200, "paid"))
        o3 = self.sub_orders()[2]
        self.assertEqual((o3["plan"], o3["cycle"], o3["business_name"], o3["competitors"]), ("lean", 3, "DrainMaster", ["A Dental", "B Dental"]))
        self.assertEqual(len(self.engine_calls), n + 1)
        self.mpay("pol_m3", reason="subscription_cycle"); self.mpay("pol_m3", reason="subscription_cycle", mid="new-id")
        self.assertEqual((len(self.engine_calls), len(self.sub_orders())), (n + 1, 3))
        text = self.page()[1].decode()
        self.assertEqual(text.count("2026-11-27: ready"), 3)

    def test_01_the_ceiling_still_applies_with_the_flag_off(self):
        self.first_cycle(); self.off()
        os.environ["AIVIS_MONTHLY_PLAN_CAP_USD"] = "3"          # one run reserves about $3: the first cycle took it
        n = len(self.engine_calls)
        self.mpay("pol_m2", reason="subscription_cycle")
        o2 = self.sub_orders()[1]
        self.assertEqual((o2["status"], len(self.engine_calls)), ("queued", n))
        self.assertIn("monthly limit reached", o2["status_note"])

    def test_01_a_crash_and_a_resume_make_no_second_order_or_run(self):
        self.first_cycle(); self.off()
        real, hits = server.pay_report, []

        def boom(*a, **k):
            if not hits:
                hits.append(1); raise RuntimeError("crash")
            return real(*a, **k)
        with mock.patch.object(server, "pay_report", boom):
            with self.assertRaises(RuntimeError):
                self.mpay("pol_m2", reason="subscription_cycle")
            self.assertEqual(self.mpay("pol_m2", reason="subscription_cycle")[1]["status"], "paid")
        self.assertEqual((len(self.sub_orders()), len(self.engine_calls)), (2, 2))

    def test_02_a_renewal_with_nothing_known_is_held_as_unknown_as_on_main(self):
        self.off(); self.intake()
        self.assertEqual(self.mpay("pol_r1", reason="subscription_cycle")[1], {"status": "unknown_product"})      # no record
        monthly.ensure_sub(self.store(), SUB2)                                                                    # a record, no profile
        self.assertEqual(self.mpay("pol_r2", reason="subscription_cycle", sid=SUB2)[1], {"status": "unknown_product"})
        self.assertEqual(len(self.engine_calls), 0)
        self.assertEqual(len([t for t in self.texts() if "UNKNOWN Polar product" in t]), 2)

    def test_02_with_the_product_setting_unset_a_known_subscription_is_held_as_unknown(self):
        self.first_cycle(); self.off()
        del os.environ["AIVIS_MONTHLY_PRODUCT"]
        self.assertEqual(self.mpay("pol_m2", reason="subscription_cycle")[1], {"status": "unknown_product"})
        self.assertEqual((len(self.engine_calls), len(self.sub_orders())), (1, 1))


class NewSignUpWhileOff(Flow):
    def test_03_a_new_sign_up_is_held_with_one_alert_and_a_replay_adds_none(self):
        self.off(); self.intake()
        events = []
        with mock.patch.object(server, "notify_event", lambda *a, **k: events.append((a, k))):
            self.assertEqual(self.mpay("pol_s1")[1], {"status": "held"})
            self.mpay("pol_s1"); self.mpay("pol_s1", mid="another-id")
        alerts = [t for t in self.texts() if "MONTHLY PLAN OFF" in t]
        self.assertEqual(alerts, ["MONTHLY PLAN OFF: Polar order pol_s1 is a $29 plan sign-up (subscription_create) but AVC_MONTHLY "
                                  "is off; nothing was run and no order was made. Refund it in Polar, or turn the plan on and "
                                  "match it by hand."])
        self.assertNotIn(BUYER, alerts[0])
        self.assertEqual([e for e in events if e[0][:1] == ("held",)], [(("held",), {"ref": "pol_s1", "ptype": "monthly"})])
        self.assertEqual((len(self.engine_calls), any(o.get("paid") for o in self.orders())), (0, False))
        self.assertEqual(self.files("subscriptions"), [])

    def test_03_the_record_has_no_email_key_so_a_later_intake_cannot_match_it(self):
        self.off(); self.intake(); self.mpay("pol_s1")
        rec = self.store().get("purchases/pol_s1.json")[0]
        self.assertEqual((rec["type"], rec["status"], rec["reason"], rec["email_key"]), ("monthly", "held", "monthly_off", ""))
        self.intake()                                                         # same email
        server.new_order(dict(ORDER, email=BUYER, paid_ref="pol_s1"), dict(ORDER, email=BUYER, consent=True))      # typed reference
        self.assertFalse(any(o.get("paid") for o in self.orders()))
        self.assertEqual((len(self.engine_calls), len([t for t in self.texts() if "MONTHLY PLAN OFF" in t])), (0, 1))
        self.assertEqual(self.store().get("purchases/pol_s1.json")[0]["order_id"], "")

    def test_03_another_product_or_no_product_setting_is_as_on_main(self):
        self.off()
        self.assertEqual(self.mpay("pol_o1", pid="00000000-0000-4000-8000-0000000000cc")[1], {"status": "unknown_product"})
        del os.environ["AIVIS_MONTHLY_PRODUCT"]
        self.assertEqual(self.mpay("pol_o2")[1], {"status": "unknown_product"})
        self.assertEqual([t for t in self.texts() if "MONTHLY PLAN OFF" in t], [])


class EventsAndRefundsWhileOff(Flow):
    def test_04_the_five_events_update_an_existing_record_and_keep_stale_protection(self):
        self.first_cycle(); self.off()
        n, orders = len(self.engine_calls), len(self.orders())
        self.sub_event("canceled", "2026-12-03T10:00:00Z", ends_at="2027-01-08T00:00:00Z")
        self.assertEqual((self.sub()["cancel_at_period_end"], self.sub()["ends_at"][:10]), (True, "2027-01-08"))
        self.sub_event("uncanceled", "2026-12-04T10:00:00Z"); self.assertFalse(self.sub()["cancel_at_period_end"])
        self.sub_event("past_due", "2026-12-05T10:00:00Z"); self.assertTrue(self.sub()["past_due"])
        self.sub_event("active", "2026-12-06T10:00:00Z"); self.assertFalse(self.sub()["past_due"])
        self.assertEqual(self.sub_event("canceled", "2026-12-01T10:00:00Z")[1], {"status": "stale"})
        self.sub_event("revoked", "2026-12-07T10:00:00Z"); self.assertEqual(self.sub()["status"], "ended")
        self.assertEqual((len(self.engine_calls), len(self.orders())), (n, orders))
        self.assertEqual(self.sub()["cycles"][0]["state"], "paid")
        # an event for a subscription that was never matched writes nothing, even while a known one exists
        self.assertEqual(self.sub_event("canceled", "2026-12-01T10:00:00Z", sid=SUB2)[1], {"status": "ignored"})
        self.assertEqual(self.files("subscriptions"), [f"{SUB}.json"])

    def test_04_an_unknown_subscription_writes_nothing_and_is_ignored(self):
        self.off()
        for kind in ("canceled", "uncanceled", "revoked", "past_due", "active"):
            self.assertEqual(self.sub_event(kind, "2026-12-01T10:00:00Z", sid=SUB2)[1], {"status": "ignored"})
        self.assertEqual((self.files("subscriptions"), self.files("subtokens")), ([], []))

    def test_04_a_record_without_a_profile_is_not_updated_while_off(self):
        monthly.ensure_sub(self.store(), SUB2); self.off()
        self.assertEqual(self.sub_event("canceled", "2026-12-01T10:00:00Z", sid=SUB2)[1], {"status": "ignored"})
        self.assertFalse(self.sub(SUB2)["cancel_at_period_end"])

    def test_05_a_cycle_refund_works_with_the_flag_off_and_a_replay_changes_nothing(self):
        self.first_cycle(); self.cycle2(); self.off()
        o2 = self.sub_orders()[1]
        self.assertEqual(self.refund("pol_m2")[1]["status"], "refunded")
        self.assertEqual(self.store().get(f"orders/{o2['order_id']}.json")[0]["status"], "refunded")
        self.assertEqual([c["state"] for c in self.sub()["cycles"]], ["paid", "refunded"])
        self.assertEqual(self.refund("pol_m2", "again")[1], {"status": "duplicate"})
        self.assertEqual(len([t for t in self.texts() if f"Order {o2['order_id']}: refunded" in t]), 1)

    def test_05_a_refund_before_the_order_exists_marks_the_payment_and_a_replay_is_a_duplicate(self):
        self.first_cycle()
        self.store().put("purchases/pol_early.json", {"ref": "pol_early", "type": "monthly", "status": "ok", "subscription_id": SUB,
                                                      "billing_reason": "subscription_cycle", "email_key": "", "order_id": "",
                                                      "paid_at": "2026-11-27T10:00:00", "done": False})
        self.off()
        self.assertEqual(self.refund("pol_early")[1], {"status": "refunded", "order_id": ""})
        self.assertEqual(self.refund("pol_early", "again")[1], {"status": "duplicate"})
        self.assertEqual(len([t for t in self.texts() if "refunded before any order existed" in t]), 1)

    def test_05_a_base_order_refund_is_as_on_main(self):
        self.off(); self.intake()
        base = next(iter(products.PRODUCTS))
        self.assertEqual(self.pay(base, "pol_b", email=BUYER)[1]["status"], "paid")
        self.assertEqual(self.refund("pol_b")[1]["status"], "refunded")


class DisplayWhileOff(Flow):
    def test_06_the_plan_page_works_for_a_valid_token_only_and_the_card_and_wording_are_hidden(self):
        oid = self.first_cycle(); tok = self.sub()["token"]; self.off()
        os.environ["AIVIS_MONTHLY_EFFECTIVE"] = "2026-12-20"
        st, body, h = self.call("GET", f"/sub/{tok}")
        self.assertEqual((st, h["Cache-Control"]), (200, "no-store")); self.assertIn("noindex", h["X-Robots-Tag"])
        self.assertIn("This plan is active.", body.decode())
        self.assertEqual(self.call("GET", f"/sub/{tok}/unsubscribe")[0], 200)
        self.assertEqual(self.call("POST", f"/sub/{tok}/unsubscribe", b"", raw=True)[0], 200)
        self.assertTrue(self.sub()["contact_optout_at"])
        for p in ("/sub/" + "A" * 22, "/sub/" + "A" * 22 + "/unsubscribe", "/sub/x"):
            self.assertEqual(self.call("GET", p)[:2], (404, b'{"error": "not found"}'), p)
        self.assertIn(f"/sub/{tok}", self.get("/status/" + self.token_of(oid))[1])
        self.assertEqual(self.call("GET", "/go/payLinkMonthly")[0], 404)
        for p in ("/", "/more.html", "/terms.html", "/refunds.html", "/privacy.html", "/thanks.html", "/llms.txt"):
            t = self.call("GET", p)[1].decode()
            for needle in ("payLinkMonthly", "monthlycard", "The monthly plan"
                           if p in ("/refunds.html", "/privacy.html", "/thanks.html") else "monthlycard", "Applies from"):
                self.assertNotIn(needle, t, p)
        self.assertIn("monthly plans are coming soon", self.call("GET", "/llms.txt")[1].decode())

    def test_07_a_first_payment_recorded_while_on_is_matched_by_an_intake_after_the_flag_is_off(self):
        self.assertEqual(self.mpay("pol_m1")[1], {"status": "unmatched"})
        self.off()
        self.intake()
        self.assertEqual(len(self.engine_calls), 1)
        o = self.sub_orders()[0]
        self.assertEqual((o["status"], o["plan"], o["cycle"], o["paid_ref"]), ("ready", "lean", 1, "pol_m1"))
        self.assertEqual(self.sub()["profile"]["business"], "DrainMaster")

    def test_08_order_date_is_not_touched(self):
        body = inspect.getsource(monthly._order_date).split('"""', 2)[2]
        self.assertNotRegex(body, r"today\(\)|now\(\)|utcnow\(\)")

    def test_09_competitors_are_carried_into_every_cycle(self):
        long = "x" * 130
        self.intake_with(f"A Dental, B Dental, C, D, E, F, G, {long}")
        self.mpay("pol_m1")
        self.assertEqual(self.sub()["profile"]["competitors"], ["A Dental", "B Dental", "C", "D", "E"])
        self.cycle2()
        self.assertEqual(self.sub_orders()[1]["competitors"], ["A Dental", "B Dental", "C", "D", "E"])
        self.assertEqual(monthly.clean_competitors([long, " ", "a"]), ["x" * 120, "a"])

    def test_09_a_b1_era_record_without_the_key_gives_no_competitors(self):
        self.first_cycle()
        rec = self.sub(); rec["profile"].pop("competitors"); self.store().put(f"subscriptions/{SUB}.json", rec, overwrite=True)
        self.cycle2()
        self.assertEqual(self.sub_orders()[1]["competitors"], [])


class ByteIdenticalToTheMergeBase(MonthlyBase):
    PATHS = list(PIN)

    def test_flag_unset_pages_equal_the_merge_base_fixture(self):
        os.environ.pop("AVC_MONTHLY")
        for stamp in (None, "2026-12-20"):
            os.environ.pop("AIVIS_MONTHLY_EFFECTIVE", None)
            if stamp:
                os.environ["AIVIS_MONTHLY_EFFECTIVE"] = stamp
            for p in self.PATHS:
                st, body, _ = self.call("GET", p)
                self.assertEqual([st, sha(body)], PIN[p], (p, stamp))

    def test_the_only_change_to_terms_is_the_removed_sentence(self):
        raw = open(os.path.join(HERE, "..", "site", "terms.html"), "rb").read()
        self.assertNotIn(b"done-for-you", raw); self.assertNotIn(b"fix pack", raw)   # deleted from the file (Polar compliance CR)
        os.environ.pop("AVC_MONTHLY")
        self.assertNotIn(b"fix pack", self.call("GET", "/terms.html")[1])
