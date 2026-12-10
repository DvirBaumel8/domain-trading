"""CR-AVC-FREEMIUM-B2, Part R1 and R2: one cancel_words(), and what a refunded month looks like on an active plan."""
import html, os

from monthly_base import MonthlyBase, monthly, server
from site_config import SUPPORT_EMAIL

TOKEN = "{{SUPPORT_EMAIL}}"
WITH_PORTAL = f"cancel from your plan page or by emailing {TOKEN} from the address you ordered with"
WITHOUT = f"cancel by emailing {TOKEN} from the address you ordered with (or from the link in your Polar receipt)"


class CancelWords(MonthlyBase):
    def test_22_valid_invalid_and_no_portal_url(self):
        os.environ["AIVIS_MONTHLY_PORTAL_URL"] = "https://polar.sh/acme/portal"
        self.assertEqual(monthly.cancel_words(), WITH_PORTAL)
        for bad in ("http://polar.sh/x", "https://evil.example/portal", "javascript:alert(1)", "https://polar.sh.evil.com/x", ""):
            os.environ["AIVIS_MONTHLY_PORTAL_URL"] = bad
            self.assertEqual(monthly.cancel_words(), WITHOUT, bad)
        del os.environ["AIVIS_MONTHLY_PORTAL_URL"]
        self.assertEqual(monthly.cancel_words(), WITHOUT)

    def test_22_the_plan_page_and_the_legal_text_use_it_and_the_address_is_escaped(self):
        self.first_cycle(); tok = self.sub()["token"]
        for portal in ("https://polar.sh/acme/portal", ""):
            if portal:
                os.environ["AIVIS_MONTHLY_PORTAL_URL"] = portal
            else:
                os.environ.pop("AIVIS_MONTHLY_PORTAL_URL", None)
            words = monthly.cancel_words().replace(TOKEN, html.escape(SUPPORT_EMAIL))
            self.assertIn(f"To stop the next payment, you can {words}.", self.call("GET", f"/sub/{tok}")[1].decode())
            terms = self.call("GET", "/terms.html")[1].decode()
            self.assertIn(f"You can {words}; cancelling stops the next payment", terms)
        self.assertNotIn(TOKEN, self.call("GET", f"/sub/{tok}")[1].decode())

    def test_22_the_words_exist_once(self):
        import inspect
        src = "".join(inspect.getsource(m) for m in (server, monthly))
        self.assertEqual(src.count("from the address you ordered with"), 2)          # the two branches of cancel_words()


class RefundedMonth(MonthlyBase):
    NOTE = "A refund covers that month only. It does not cancel the plan; to stop the next payment, cancel (see below)."

    def test_23_a_refunded_cycle_on_an_active_plan(self):
        self.first_cycle(); tok = self.sub()["token"]
        self.mpay("pol_m2", reason="subscription_cycle")
        self.assertNotIn(self.NOTE, self.call("GET", f"/sub/{tok}")[1].decode())
        spent = [o.get("spent_usd") for o in self.sub_orders()]
        self.refund("pol_m2")
        t = self.call("GET", f"/sub/{tok}")[1].decode()
        self.assertIn("refunded", t); self.assertIn(self.NOTE, t)
        self.assertIn("This plan is active.", t)
        self.assertEqual((self.sub()["status"], self.sub()["cycles"][1]["state"]), ("active", "refunded"))
        self.assertEqual(len(self.engine_calls), 2)                                    # no re-run
        led = self.store().get("monthly_spend/2026-12.json")[0]["orders"]
        self.assertEqual(sorted(led.values()), sorted(float(x) for x in spent))      # the spend stays in the ledger
        self.assertLess(t.index(self.NOTE), t.index("Your monthly re-checks"))

    def test_23_an_ended_plan_does_not_show_the_note(self):
        self.first_cycle(); tok = self.sub()["token"]
        self.mpay("pol_m2", reason="subscription_cycle"); self.refund("pol_m2")
        self.sub_event("revoked", "2026-12-07T10:00:00Z")
        self.assertNotIn(self.NOTE, self.call("GET", f"/sub/{tok}")[1].decode())
