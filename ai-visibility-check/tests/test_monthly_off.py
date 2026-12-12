"""Monthly plan, B1: with AVC_MONTHLY unset, pages and webhook handling are those of main. (The same pages were also
hashed against a checkout of main by hand; the PR description says how.)"""
import json, os, re

from monthly_base import BUYER, MPID, SUB, MonthlyBase, delivery, monthly, products

PATHS = ["/", "/more.html", "/terms.html", "/privacy.html", "/refunds.html", "/faq.html", "/reserve.html", "/agency.html",
         "/assets/app.js", "/assets/config.js", "/assets/style.css", "/sitemap.xml", "/llms.txt", "/robots.txt"]
TOKEN = "A" * 22
NEW_FOLDERS = ("subscriptions", "subtokens", "monthly_spend", "monthly_marks")


def norm(b):
    return re.sub(rb"127\.0\.0\.1:\d+", b"HOST", b)


class FlagOff(MonthlyBase):
    def setUp(self):
        super().setUp()
        del os.environ["AVC_MONTHLY"]                  # unset; the other monthly settings stay as if configured early

    def snapshot(self):
        out = {}
        for p in PATHS + [f"/sub/{TOKEN}", f"/sub/{TOKEN}/unsubscribe", "/go/payLinkMonthly", "/go/payLinkCheck"]:
            st, body, h = self.call("GET", p)
            out[p] = (st, norm(body), h.get("Content-Type"), h.get("Cache-Control"))
        return out

    def test_flag_off_pages_and_webhooks_are_byte_identical_to_main(self):
        unset = self.snapshot()
        for v in ("0", "", "true", "yes", "on", " 1", "1 "):
            os.environ["AVC_MONTHLY"] = v
            self.assertEqual(self.snapshot(), unset, repr(v))
        del os.environ["AVC_MONTHLY"]
        for p in (f"/sub/{TOKEN}", f"/sub/{TOKEN}/unsubscribe", "/go/payLinkMonthly"):
            self.assertEqual(unset[p][:2], (404, b'{"error": "not found"}'), p)
        self.assertEqual(self.call("POST", f"/sub/{TOKEN}/unsubscribe", b"x", raw=True)[0], 404)
        for p in PATHS:
            self.assertNotIn(b"payLinkMonthly", unset[p][1]); self.assertNotIn(b"/sub/", unset[p][1])

    def test_health_has_the_three_booleans_as_false(self):
        h = json.loads(self.call("GET", "/health/full")[1])
        self.assertIs(h["monthly"], False); self.assertIs(h["monthly_ready"], False); self.assertIs(h["monthly_public"], False)
        os.environ["AVC_MONTHLY"] = "1"
        h = json.loads(self.call("GET", "/health/full")[1])
        self.assertIs(h["monthly"], True); self.assertIs(h["monthly_ready"], True)
        os.environ["AIVIS_MONTHLY_PLAN_CAP_USD"] = "0"
        self.assertIs(json.loads(self.call("GET", "/health/full")[1])["monthly_ready"], False)
        os.environ["AIVIS_MONTHLY_PLAN_CAP_USD"] = "30"; os.environ["AIVIS_MONTHLY_LINK"] = "https://x.example/"
        self.assertIs(json.loads(self.call("GET", "/health/full")[1])["monthly_ready"], False)
        for v in h.values():
            self.assertNotIsInstance(v, (dict, list))
        self.assertNotIn(MPID, json.dumps(h))

    def test_subscription_payments_of_an_unknown_product_are_held_as_on_main(self):
        """B2 (Part L): the configured product's new sign-up is held with its own alert (tests/test_monthly_flagoff.py);
        any other product is still an unknown product, exactly as on main."""
        self.intake()
        code, res = self.mpay("pol_off_cc", pid="00000000-0000-4000-8000-0000000000cc")
        self.assertEqual((code, res), (200, {"status": "unknown_product"}))
        code, res = self.mpay("pol_off_aa", pid=MPID)
        self.assertEqual((code, res), (200, {"status": "held"}))
        self.assertEqual(self.engine_calls, []); self.assertFalse(any(o.get("paid") for o in self.orders()))
        self.assertEqual(len([t for t in self.texts() if "UNKNOWN Polar product" in t]), 1)
        self.assertEqual(len([t for t in self.texts() if "MONTHLY PLAN OFF" in t]), 1)
        rec = self.store().get("purchases/pol_off_cc.json")[0]
        self.assertEqual((rec["type"], "subscription_id" in rec), ("unknown", False))

    def test_subscription_events_are_ignored_and_nothing_is_written(self):
        for kind in ("canceled", "uncanceled", "revoked", "past_due", "active"):
            body = json.dumps({"type": "subscription." + kind, "data": {"id": SUB, "modified_at": "2026-12-01T10:00:00Z"}}).encode()
            self.assertEqual(self.hook(body, "off-" + kind)[1], {"status": "ignored"})
            self.assertNotIn("data", self.store().get(f"events/off-{kind}.json")[0])
        for f in NEW_FOLDERS:
            self.assertEqual(self.files(f), [], f)

    def test_a_refund_of_an_unknown_payment_is_as_on_main(self):
        self.assertEqual(self.refund("pol_x")[1], {"status": "ignored"})

    def test_constants_hooks_and_orders_are_as_on_main(self):
        self.assertEqual(products.autorun_types(), products.AUTORUN_TYPES | {"monthly", "accuracy"})      # B2: a monthly record is matched whatever the flag
        self.assertEqual(set(products.known_types()), set(products.TYPES) | {"monthly", "accuracy"})
        self.assertEqual(products.monthly_pay_links(), {}); self.assertIsNone(products.monthly_info(MPID))
        self.assertFalse(monthly.on()); self.assertFalse(monthly.ready())
        st = self.store()
        self.assertEqual(delivery.GATE(st, {"order_id": "ORD-261208-aaaaaa"}), "")
        self.assertEqual(delivery.STATUS_EXTRA(st, {"order_id": "x"}), "")
        self.intake()
        self.assertEqual(self.pay(next(iter(products.PRODUCTS)), "pol_b", email=BUYER)[1]["status"], "paid")
        o = [x for x in self.orders() if x.get("paid")][0]
        self.assertNotIn("subscription_id", o); self.assertEqual(o["plan"], "check")
        self.assertNotIn("/sub/", self.get("/status/" + o["token"])[1])
