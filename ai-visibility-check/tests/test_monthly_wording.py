"""CR-AVC-FREEMIUM-B2, Part W: the wording is the contract. Served only with AVC_MONTHLY=1 and a valid AIVIS_MONTHLY_EFFECTIVE;
every number and claim is tied to the constant or the behaviour in the code. No engine, no network."""
import datetime, html, os, re, tempfile

from monthly_base import MonthlyBase, delivery, monthly, products
import monthly_copy as mc
import test_avc_copy_leftovers as cl
from aivis import free_config
from aivis.order import LEAN_POOL_MAX_DAYS, TIERS
from site_config import SUPPORT_EMAIL

STAMP = "2026-12-20"
DATE = "20 December 2026"
PAGES = ("/terms.html", "/refunds.html", "/privacy.html", "/thanks.html", "/", "/more.html")


class Wording(MonthlyBase):
    def setUp(self):
        super().setUp()
        for k in ("AVC_FREEMIUM_UI", "AIVIS_BUYER_EMAIL", "AIVIS_ANSWER_POOL_DIR", "AIVIS_POOL_DAYS", "AIVIS_MONTHLY_PORTAL_URL"):
            os.environ.pop(k, None)

    def txt(self, path):
        st, body, _ = self.call("GET", path)
        self.assertEqual(st, 200, path)
        return body.decode()

    def stamp(self):
        os.environ["AIVIS_MONTHLY_EFFECTIVE"] = STAMP

    def monthly_blocks(self):
        """Every piece of monthly text the served pages carry with the stamp (for the banned-word test)."""
        self.stamp()
        return [mc.terms_service_sentence(), mc.terms_cancel_sentence(), mc.terms_section(), mc.refunds_section(),
                mc.privacy_item(), mc.privacy_paragraph(), mc.thanks_paragraph(), mc.card_html(), mc.REFUNDS_PARA_ADD]

    # 24
    def test_24_flag_on_without_a_stamp_is_main_plus_c3_minus_the_fix_pack_sentence(self):
        on = {p: self.txt(p) for p in PAGES}
        os.environ.pop("AVC_MONTHLY")
        off = {p: self.txt(p) for p in PAGES}
        for p in PAGES:
            if p != "/terms.html":
                self.assertEqual(on[p], off[p], p)
            for needle in ("Applies from", "<h2>The monthly plan", "monthly plan has its own section", "Signed up for the monthly plan"):
                self.assertNotIn(needle, on[p])
        self.assertNotIn("done-for-you fix pack", on["/terms.html"]); self.assertNotIn("fix pack", on["/terms.html"])
        self.assertIn("The monthly plan renews each month until you cancel. You can cancel by emailing", on["/terms.html"])
        self.assertNotIn("The monthly plan renews", off["/terms.html"])
        c3 = ("The monthly plan renews each month until you cancel. You can "
              + monthly.cancel_words().replace("{{SUPPORT_EMAIL}}", html.escape(SUPPORT_EMAIL))
              + "; cancelling stops the next payment and the current month's report stays.")
        self.assertEqual(on["/terms.html"].replace(" " + c3, ""), off["/terms.html"])       # nothing else differs from flag off

    def test_24_flag_on_with_the_stamp_every_swap_once_in_its_place(self):
        self.stamp()
        t, r, p, th = (self.txt(x) for x in ("/terms.html", "/refunds.html", "/privacy.html", "/thanks.html"))
        s = html.escape(SUPPORT_EMAIL)
        self.assertEqual(t.count(mc.terms_service_sentence()), 1)
        self.assertLess(t.index("<h2>The service</h2>"), t.index(mc.terms_service_sentence()))
        self.assertLess(t.index(mc.terms_service_sentence()), t.index("<h2>No guaranteed results</h2>"))
        cancel = mc.terms_cancel_sentence().replace("{{SUPPORT_EMAIL}}", s)
        self.assertEqual(t.count(html.escape(cancel, quote=False).replace("&#x27;", "'")), 1)
        self.assertLess(t.index("<h2>Payment and cancellation</h2>"), t.index(cancel)); self.assertLess(t.index(cancel), t.index("<h2>Intellectual property</h2>"))
        section = mc.terms_section().replace("{{SUPPORT_EMAIL}}", s)
        self.assertEqual(t.count(section), 1)
        self.assertEqual(t.index(section) + len(section), t.index("<h2>Intellectual property</h2>"))
        self.assertIn(f'<p class="updated">Applies from {DATE}.</p>', section)
        self.assertEqual(t.count("fix pack"), 1); self.assertIn("does not include a fix pack", t)
        self.assertEqual(r.count(mc.refunds_section()), 1)
        self.assertEqual(r.index(mc.refunds_section()) + len(mc.refunds_section()), r.index("<h2>What we do not refund</h2>"))
        self.assertEqual(r.count("The monthly plan has its own section below.</p>"), 1)
        self.assertLess(r.index("applies equally to an add-on or bundle deliverable. The monthly plan has its own section below."),
                        r.index("<h2>If we don't deliver</h2>"))
        self.assertEqual(p.count(mc.privacy_item()), 1); self.assertEqual(p.count(mc.privacy_paragraph()), 1)
        self.assertEqual(p.index(mc.privacy_item()) + len(mc.privacy_item()), p.index("</ul>", p.index(mc.privacy_item())))
        self.assertLess(p.index("unless we must keep it by law.</p>"), p.index("<b>Monthly plan.</b>"))
        self.assertEqual(th.count(mc.thanks_paragraph()), 1)
        self.assertEqual(th.index(mc.thanks_paragraph()) + len(mc.thanks_paragraph()), th.index('<form id="intake" class="card">'))

    def test_24_flag_off_only_the_fix_pack_sentence_is_gone(self):
        os.environ.pop("AVC_MONTHLY"); self.stamp()
        for p in PAGES:
            t = self.txt(p)
            for needle in ("Applies from", "monthlycard", "Signed up for the monthly plan", "has its own section"):
                self.assertNotIn(needle, t, p)
        self.assertNotIn("fix pack", self.txt("/terms.html"))

    def test_24_both_flags_on_the_privacy_list_order_is_free_check_gate_then_monthly(self):
        for order in (("AVC_FREEMIUM_UI", "AVC_MONTHLY"), ("AVC_MONTHLY", "AVC_FREEMIUM_UI")):
            os.environ.pop("AVC_MONTHLY", None); os.environ.pop("AVC_FREEMIUM_UI", None)
            for k in order:
                os.environ[k] = "1"
            self.stamp()
            p = self.txt("/privacy.html")
            i, j, k = p.index("<li><b>Free check:</b>"), p.index("<li><b>Email gate:</b>"), p.index("<li><b>Monthly plan:</b>")
            self.assertLess(i, j); self.assertLess(j, k)
            self.assertEqual(p.count("<li><b>Monthly plan:</b>"), 1); self.assertEqual(p.count("<li><b>Email gate:</b>"), 1)
            self.assertLess(k, p.index("</ul>", k))

    def test_24_a_stamp_that_is_not_a_date_counts_as_unset(self):
        for bad in ("", "2026-02-30", "20 Dec 2026", "tomorrow", "2026-12-2", "2026/12/20"):
            os.environ["AIVIS_MONTHLY_EFFECTIVE"] = bad
            self.assertIsNone(mc.effective(), bad)
            self.assertNotIn("Applies from", self.txt("/terms.html"), bad)
        os.environ["AIVIS_MONTHLY_EFFECTIVE"] = " 2026-12-20 "
        self.assertEqual(mc.date_text(), DATE)

    # 25 claims versus code
    def test_25_the_numbers_equal_the_constants(self):
        self.stamp()
        t, r = self.txt("/terms.html"), self.txt("/refunds.html")
        n, rep = TIERS["lean"]
        self.assertEqual(re.search(r"costs \$(\d+) a month", t).group(1), str(products.MONTHLY_PRICE_USD))
        self.assertEqual(re.search(r"the same (\d+) questions for your business", t).group(1), str(n))
        self.assertIn("ChatGPT, Gemini and Claude once each", t); self.assertEqual(rep, 1)
        from aivis import config
        self.assertEqual(config.PAID_ENGINES, ("openai", "gemini", "claude"))
        self.assertIn(f"({mc.engines_text()})", r)
        self.assertIn(f"lighter check than the ${mc.base_price()} report", t)
        self.assertEqual(mc.base_price(), 149)
        self.assertIn(f"We aim to cancel within {mc.CANCEL_BUSINESS_DAYS} business days of your email", t)
        self.assertEqual(mc.CANCEL_BUSINESS_DAYS, 2)
        self.assertIn(f"The monthly plan (${products.MONTHLY_PRICE_USD} a month)", r)

    def test_25_five_business_days_is_the_refund_task_due_date(self):
        self.stamp()
        days = [int(x) for x in re.findall(r"<b>(\d+) business days</b>", self.txt("/refunds.html")[self.txt("/refunds.html").index("The monthly plan ($"):])]
        self.assertEqual(days, [5])
        self.first_cycle(); self.mpay("pol_m2", reason="subscription_cycle")
        oid = self.sub_orders()[1]["order_id"]
        monday = datetime.datetime(2026, 11, 23, 10, 0)
        o = self.store().get(f"orders/{oid}.json")[0]
        o.update(paid_at=monday.isoformat(), created_at=monday.isoformat()); self.store().put(f"orders/{oid}.json", o, overwrite=True)
        due = datetime.date.fromisoformat(delivery.open_refund_task(self.store(), oid, "overdue"))
        self.assertEqual((due - monday.date()).days, 7)                    # five business days after a Monday is the next Monday
        self.assertEqual(due, products.add_business_days(monday, days[0]))
        self.assertEqual(mc.REFUND_BUSINESS_DAYS, 5)

    def test_25_no_payment_no_run(self):
        self.first_cycle(); n = len(self.engine_calls)
        for kind in ("past_due", "active", "canceled"):
            self.sub_event(kind, f"2026-12-0{len(kind) % 9 + 1}T10:00:00Z")
        self.assertEqual((len(self.engine_calls), len(self.sub_orders())), (n, 1))

    def test_25_a_refunded_payment_keeps_the_plan_active_and_a_cancel_keeps_the_report(self):
        oid = self.first_cycle(); tok = self.sub()["token"]
        self.mpay("pol_m2", reason="subscription_cycle"); self.refund("pol_m2")
        self.assertEqual(self.sub()["status"], "active")
        n = len(self.engine_calls)
        self.sub_event("canceled", "2026-12-05T10:00:00Z", ends_at="2027-01-08T00:00:00Z")
        self.assertEqual(len(self.engine_calls), n)
        self.assertIn(f'/r/{self.token_of(oid)}', self.call("GET", f"/sub/{tok}")[1].decode())
        self.assertEqual(self.call("GET", "/r/" + self.token_of(oid))[0], 200)

    def test_25_the_links_need_a_token_and_stop_emails_stores_the_time(self):
        self.first_cycle(); tok = self.sub()["token"]
        self.assertEqual(self.call("GET", "/sub/" + "B" * 22)[0], 404)
        self.assertEqual(self.call("GET", "/r/" + "B" * 22)[0], 404)
        self.assertEqual(self.sub()["contact_optout_at"], "")
        self.call("POST", f"/sub/{tok}/unsubscribe", b"", raw=True)
        self.assertTrue(self.sub()["contact_optout_at"])

    def test_25_the_pool_sentence_takes_its_days_from_the_code_and_only_with_the_pool_on(self):
        self.stamp()
        self.assertNotIn("we may reuse them", self.txt("/terms.html"))
        os.environ["AIVIS_ANSWER_POOL_DIR"] = tempfile.mkdtemp()
        for configured, want in (("7", 7), ("365", LEAN_POOL_MAX_DAYS), ("3", 3), (None, 7)):
            os.environ.pop("AIVIS_POOL_DAYS", None)
            if configured:
                os.environ["AIVIS_POOL_DAYS"] = configured
            t = self.txt("/terms.html")
            self.assertIn(f"Where we collected answers to the same question in the same city and trade within the last {want} days, "
                          "we may reuse them, and the report says so.", t, configured)
            self.assertNotIn("for another business", t)
        os.environ["AIVIS_POOL_DAYS"] = "0"
        self.assertNotIn("we may reuse them", self.txt("/terms.html"))
        self.assertEqual(LEAN_POOL_MAX_DAYS, 14)

    def test_25_the_email_sentence_only_with_the_buyer_email_on(self):
        self.stamp()
        s = "When a re-check is ready we also email you the link."
        self.assertNotIn(s, self.txt("/terms.html"))
        os.environ["AIVIS_BUYER_EMAIL"] = "1"
        self.assertEqual(self.txt("/terms.html").count(s), 1)

    def test_25_no_fix_pack_guarantee_unlimited_or_discount_in_the_monthly_blocks(self):
        for block in self.monthly_blocks():
            low = block.lower().replace("does not include a fix pack", "")
            for banned in ("fix pack", "guarantee", "unlimited", "discount", "free trial", "coupon"):
                self.assertNotIn(banned, low, block[:60])

    def test_25_the_support_address_comes_from_the_token_and_is_never_typed(self):
        self.stamp()
        for block in (mc.terms_section(), mc.terms_cancel_sentence()):
            self.assertNotIn("@", block)
        self.assertIn(html.escape(SUPPORT_EMAIL), self.txt("/terms.html"))
        self.assertNotIn("{{", self.txt("/terms.html"))

    # 26
    def test_26_removing_an_anchor_makes_the_guard_fail_and_every_anchor_is_in_its_file(self):
        self.assertEqual(cl.missing_anchors(cl.site_file), [])
        mine = {"terms.html": [mc.TERMS_SERVICE_ANCHOR, mc.TERMS_SECTION_ANCHOR], "refunds.html": [mc.REFUNDS_PARA_ANCHOR, mc.REFUNDS_SECTION_ANCHOR],
                "privacy.html": [mc.PRIVACY_PARA_ANCHOR], "thanks.html": [mc.THANKS_ANCHOR], "index.html": [mc.INDEX_ANCHOR],
                "more.html": [mc.MORE_ANCHOR]}
        for name, anchors in mine.items():
            for a in anchors:
                self.assertIn(a, cl.swap_anchors()[name])
                edited = lambda n, a=a, name=name: cl.site_file(n).replace(a, b"") if n == name else cl.site_file(n)
                self.assertIn((name, a), cl.missing_anchors(edited))

    def test_26_index_has_the_price_card_token_twice_and_the_anchor_once(self):
        raw = cl.site_file("index.html")
        self.assertEqual(raw.count(b"{{PRICE_CARD}}"), 2); self.assertEqual(raw.count(mc.INDEX_ANCHOR), 1)

    # 27, 28
    def test_27_28_no_free_check_code_and_the_budgets_are_untouched(self):
        import inspect
        for mod in (mc,):
            src = inspect.getsource(mod)
            for banned in ("free_caps", "free_config", "findings"):
                self.assertNotIn("import " + banned, src)
        self.assertEqual(free_config.DEFAULT_FINDINGS_MONTHLY_USD, 4.00)
        self.assertEqual(free_config.FINDINGS_FLOOR_USD, 1.00)
