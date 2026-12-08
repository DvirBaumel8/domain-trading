"""Monthly plan, B1: the subscriber page, cancel link, unsubscribe, rate limit, status link, budgets untouched."""
import ast, html, os, re

from monthly_base import BUYER, MonthlyBase, delivery, monthly
from aivis import free_caps, free_config  # noqa: E402  (after monthly_base, which sets the path)


class Page(MonthlyBase):
    def setUp(self):
        super().setUp()
        self.oid = self.first_cycle()
        self.tok = self.sub()["token"]

    def page(self, path=None, method="GET", **kw):
        return self.call(method, path or f"/sub/{self.tok}", raw=isinstance(kw.get("body"), bytes), **kw)

    def test_unknown_and_malformed_tokens_are_404(self):
        for t in ("A" * 22, "x", "A" * 21, "A" * 23, self.tok[:-1] + ("A" if self.tok[-1] != "A" else "B"), "../etc/passwd"):
            self.assertEqual(self.page(f"/sub/{t}")[0], 404, t)
            self.assertEqual(self.page(f"/sub/{t}/unsubscribe")[0], 404, t)
            self.assertEqual(self.page(f"/sub/{t}/unsubscribe", "POST", body=b"")[0], 404, t)

    def test_headers_and_content(self):
        st, body, h = self.page()
        text = body.decode()
        self.assertEqual(st, 200)
        self.assertIn("noindex", h["X-Robots-Tag"]); self.assertEqual(h["Cache-Control"], "no-store")
        self.assertEqual(h["Referrer-Policy"], "no-referrer")
        self.assertIn(html.escape(monthly.PLAN_TEXT), text); self.assertIn("This plan is active.", text)
        self.assertIn(f'<a href="/r/{self.token_of(self.oid)}">Open the report</a>', text)
        self.assertIn("Cancel from the link in your Polar receipt.", text)
        for secret in (BUYER, "spent", "$2.9", "DrainMaster", "Plumber"):
            self.assertNotIn(secret, text)

    def test_only_ready_cycles_are_linked(self):
        os.environ["AIVIS_ORDER_CAP_USD"] = "3"                     # the next cycle is held
        self.hook(self.mbody("pol_m2", reason="subscription_cycle"), "evt-m2")
        o2 = self.sub_orders()[1]
        self.assertTrue(o2["status_note"].startswith("held"))
        text = self.page()[1].decode()
        self.assertNotIn(o2["token"], text); self.assertIn("waiting to start", text)
        self.assertEqual(text.count("Open the report"), 1)
        self.refund("pol_m1")
        text = self.page()[1].decode()
        self.assertNotIn("Open the report", text); self.assertIn("refunded", text)
        self.assertLess(text.index("2026-11-27: waiting"), text.index("2026-11-27: refunded"))     # newest first

    def test_state_words(self):
        self.sub_event("canceled", "2026-12-01T10:00:00Z", ends_at="2027-01-08T00:00:00Z")
        self.assertIn("ends on 2027-01-08, no further payment", self.page()[1].decode())
        self.sub_event("past_due", "2026-12-02T10:00:00Z")
        self.assertIn("payment failed, please update your payment method in Polar", self.page()[1].decode())
        self.sub_event("revoked", "2026-12-03T10:00:00Z")
        self.assertIn("This plan has ended.", self.page()[1].decode())

    def test_hostile_values_are_escaped_or_dropped(self):
        self.sub_event("canceled", "2026-12-04T10:00:00Z", ends_at="<script>alert(1)</script>")
        self.assertNotIn("<script>alert", self.page()[1].decode())
        os.environ["AIVIS_MONTHLY_PORTAL_URL"] = "https://polar.sh/portal?a=1&b=2"
        self.assertIn('href="https://polar.sh/portal?a=1&amp;b=2"', self.page()[1].decode())

    def test_the_cancel_link_only_for_a_polar_host(self):
        good = ("https://polar.sh/acme/portal", "https://sandbox.polar.sh/acme/portal?x=1", "https://polar.sh")
        bad = ("http://polar.sh/x", "https://evilpolar.sh/x", "https://polar.sh.evil.com/x", "https://x@polar.sh/x",
               "javascript:alert(1)", "https://polar.sh/x\"onmouseover=1", "ftp://polar.sh", "https://evil.example/polar.sh", "")
        for u in good:
            os.environ["AIVIS_MONTHLY_PORTAL_URL"] = u
            self.assertIn(f'href="{u}"', self.page()[1].decode(), u)
        for u in bad:
            os.environ["AIVIS_MONTHLY_PORTAL_URL"] = u
            text = self.page()[1].decode()
            self.assertIn("Cancel from the link in your Polar receipt.", text, u)
            self.assertNotIn("polar.sh/x", text)

    def test_get_unsubscribe_changes_nothing_and_post_sets_the_flag(self):
        path = f"/sub/{self.tok}/unsubscribe"
        st, body, _ = self.page(path)
        self.assertEqual(st, 200)
        self.assertIn("This does not cancel the plan; cancelling stops the next payment.", body.decode())
        self.assertIn("<form", body.decode())
        self.assertEqual(self.sub()["contact_optout_at"], "")
        st, body, h = self.page(path, "POST", body=b"List-Unsubscribe=One-Click")
        self.assertEqual(st, 200); self.assertTrue(self.sub()["contact_optout_at"])
        self.assertEqual(h["Cache-Control"], "no-store")
        first = self.sub()["contact_optout_at"]
        self.page(path, "POST", body=b"")
        self.assertEqual(self.sub()["contact_optout_at"], first)
        self.assertIn("No more emails", self.page(path)[1].decode())

    def test_optout_skips_the_ready_email_without_an_alert(self):
        os.environ["AIVIS_BUYER_EMAIL"] = "1"
        sent = []
        delivery.MAILER = lambda **kw: sent.append(kw["to"]) or True
        self.page(f"/sub/{self.tok}/unsubscribe", "POST", body=b"")
        self.hook(self.mbody("pol_m2", reason="subscription_cycle"), "evt-m2")
        o2 = self.sub_orders()[1]
        self.assertEqual((o2["status"], sent), ("ready", []))
        self.assertEqual(o2["buyer_email_skipped"], "optout"); self.assertFalse(o2.get("buyer_emailed"))
        self.assertFalse(any("ready email not sent" in t for t in self.texts()))
        self.assertFalse(o2.get("buyer_email_alerted"))

    def test_without_optout_the_email_goes(self):
        os.environ["AIVIS_BUYER_EMAIL"] = "1"
        sent = []
        delivery.MAILER = lambda **kw: sent.append(kw["to"]) or True
        self.hook(self.mbody("pol_m2", reason="subscription_cycle"), "evt-m2")
        self.assertEqual(sent, [BUYER])

    def test_the_31st_request_a_minute_is_429(self):
        monthly.reset_limits()
        codes = [self.page()[0] for _ in range(31)]
        self.assertEqual(codes[:30], [200] * 30); self.assertEqual(codes[30], 429)
        self.assertEqual(self.page("/sub/" + "B" * 22)[0], 429)
        self.mono_t += 61
        self.assertEqual(self.page()[0], 200)

    def test_status_page_links_to_the_plan_page(self):
        text = self.get("/status/" + self.token_of(self.oid))[1]
        self.assertIn(f'<a href="/sub/{self.tok}">Your monthly plan page</a>', text)
        self.hook(self.mbody("pol_m2", reason="subscription_cycle"), "evt-m2")
        self.assertIn(f"/sub/{self.tok}", self.get("/status/" + self.sub_orders()[1]["token"])[1])


class BudgetsUntouched(MonthlyBase):
    def test_numbers_and_state_are_as_before(self):
        for k in ("AVC_FINDINGS_MONTHLY_USD", "AVC_FINDINGS_DAILY_MAX"):
            os.environ.pop(k, None)
        self.assertEqual(free_config.DEFAULT_FINDINGS_MONTHLY_USD, 4.00)
        self.assertEqual(free_config.findings_monthly_usd(), 4.0)
        self.assertEqual(free_config.DEFAULT_FINDINGS_DAILY_MAX, 25); self.assertEqual(free_config.findings_daily_max(), 25)
        self.assertEqual(free_config.FINDINGS_FLOOR_USD, 1.00)
        before = repr(vars(free_caps.LEDGER)) if hasattr(free_caps.LEDGER, "__dict__") else ""
        self.first_cycle()
        self.hook(self.mbody("pol_m2", reason="subscription_cycle"), "evt-m2")
        self.assertEqual(self.files("findings"), [])
        self.assertEqual(repr(vars(free_caps.LEDGER)) if hasattr(free_caps.LEDGER, "__dict__") else "", before)

    def test_the_module_imports_no_free_check_or_findings_code(self):
        tree = ast.parse(open(os.path.join(os.path.dirname(monthly.__file__), "monthly.py")).read())
        names = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                names |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                names |= {n.module or ""} | {f"{n.module}.{a.name}" for a in n.names}
        self.assertFalse([n for n in names if re.search(r"free_caps|free_config|findings", n)], names)
