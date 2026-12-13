"""Monthly plan, B1: the product from the environment, check_payment, the constants, /go/payLinkMonthly, TRACK."""
from server_base import go_dest  # noqa: E402
import os
from unittest import mock

from monthly_base import MLINK, MPID, SUB, MonthlyBase, delivery, monthly, products, server  # noqa: F401

D = {"billing_reason": "subscription_create", "net_amount": 2900, "subscription_id": SUB}
M = {"type": "monthly", "price_usd": 29}
B = {"type": "base", "price_usd": 149}


class CheckPayment(MonthlyBase):
    def test_accepts_create_and_cycle_at_29_or_more_with_a_subscription_id(self):
        for reason in ("subscription_create", "subscription_cycle"):
            for amount in (2900, 3000, "2900"):
                self.assertEqual(products.check_payment({**D, "billing_reason": reason, "net_amount": amount}, M), (True, ""))

    def test_holds_everything_else(self):
        for bad in ({"billing_reason": "purchase"}, {"billing_reason": "subscription_update"},
                    {"billing_reason": "subscription_meter_cycle"}, {"billing_reason": None}, {"net_amount": 2899},
                    {"net_amount": None}, {"net_amount": "x"}, {"net_amount": 0}, {"subscription_id": None},
                    {"subscription_id": "../x"}, {"subscription_id": 5}, {"subscription_id": ""}):
            ok, why = products.check_payment({**D, **bad}, M)
            self.assertFalse(ok, bad); self.assertTrue(why)

    def test_lowest_of_the_amounts_counts(self):
        self.assertFalse(products.check_payment({**D, "total_amount": 2900, "net_amount": 2500}, M)[0])

    def test_other_products_still_need_purchase(self):
        self.assertTrue(products.check_payment({"billing_reason": "purchase", "net_amount": 14900}, B)[0])
        for reason in ("subscription_create", "subscription_cycle"):
            self.assertFalse(products.check_payment({"billing_reason": reason, "net_amount": 14900, "subscription_id": SUB}, B)[0])


class Constants(MonthlyBase):
    def test_the_three_constants_are_as_on_main(self):
        self.assertEqual(sorted(p["type"] for p in products.PRODUCTS.values()),
                         ["base", "bundle", "content", "listings", "listings_check", "maps"])
        self.assertEqual(products.AUTORUN_TYPES, frozenset({"base", "bundle"}))
        self.assertEqual(set(products.TYPES), {"base", "bundle", "content", "listings", "listings_check", "maps"})

    def test_functions_add_monthly_whatever_the_flag_and_the_constants_are_unchanged(self):
        """B2 (Part L): a monthly purchase record is matched whatever the flag; PRODUCTS, AUTORUN_TYPES and TYPES stay as on main."""
        for flag in ("1", "0", None):
            os.environ.pop("AVC_MONTHLY", None)
            if flag:
                os.environ["AVC_MONTHLY"] = flag
            self.assertIn("monthly", products.autorun_types()); self.assertIn("monthly", products.known_types())
        self.assertEqual(products.AUTORUN_TYPES, frozenset({"base", "bundle"}))
        self.assertEqual(set(products.TYPES), {"base", "maps", "listings_check", "listings", "content", "bundle"})
        self.assertEqual(len(products.PRODUCTS), 6)

    def test_price_lives_in_one_constant(self):
        self.assertEqual(products.MONTHLY_PRICE_USD, 29)
        self.assertIn("$29 a month", monthly.PLAN_TEXT)

    def test_product_and_link_only_when_valid_and_flag_on(self):
        self.assertEqual(products.monthly_info(MPID)["type"], "monthly")
        self.assertIsNone(products.monthly_info("00000000-0000-4000-8000-0000000000bb"))
        base_pid = next(iter(products.PRODUCTS))
        os.environ["AIVIS_MONTHLY_PRODUCT"] = base_pid          # a clashing id is ignored
        self.assertIsNone(products.monthly_info(base_pid)); self.assertEqual(products.monthly_product_id(), "")
        os.environ["AIVIS_MONTHLY_PRODUCT"] = MPID
        os.environ["AIVIS_MONTHLY_LINK"] = "https://evil.example/polar_cl_x"
        self.assertEqual(products.monthly_pay_links(), {})
        os.environ["AIVIS_MONTHLY_LINK"] = MLINK
        self.assertEqual(products.monthly_pay_links(), {"payLinkMonthly": MLINK})
        os.environ["AVC_MONTHLY"] = ""
        self.assertEqual(products.monthly_pay_links(), {}); self.assertIsNone(products.monthly_info(MPID))


class Webhook(MonthlyBase):
    def test_a_payment_below_29_is_held_and_runs_nothing(self):
        self.intake()
        code, res = self.mpay("pol_low", amount=2800)
        self.assertEqual((code, res["status"]), (200, "held"))
        self.assertEqual(self.engine_calls, []); self.assertEqual(self.sub_orders(), [])
        self.assertTrue(any("needs manual review" in t for t in self.texts()))

    def test_purchase_and_missing_subscription_id_are_held(self):
        self.assertEqual(self.mpay("pol_p", reason="purchase")[1]["status"], "held")
        self.assertEqual(self.mpay("pol_n", sid=None)[1]["status"], "held")
        self.assertEqual(self.engine_calls, [])

    def test_go_page_carries_the_ref(self):
        st, body, h = self.call("GET", "/go/payLinkMonthly?ref=li-test")
        self.assertEqual(st, 200); self.assertNotIn("Location", h)
        self.assertEqual(go_dest(body), MLINK + "?reference_id=li-test")

    def test_track_counts_once_each(self):
        with mock.patch.object(server.track, "record") as rec:
            self.intake()
            self.mpay("pol_t1", extra={"metadata": {"reference_id": "li-a"}})
            self.mpay("pol_t1", mid="again")                                 # replay: not counted again
            self.mpay("pol_t2", reason="subscription_cycle", extra={"metadata": {"reference_id": "li-a"}})
        calls = [c.args for c in rec.call_args_list if c.args[0] in ("paid_order", "renewal")]
        self.assertEqual(calls, [("paid_order", "li-a"), ("renewal", "li-a")])
