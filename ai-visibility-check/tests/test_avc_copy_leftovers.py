"""CR-AVC-COPY-LEFTOVERS: C2, C3, C5, R2, F1, F2, B1, B2. Offline: no socket beyond the loopback test server, no provider.
`tests/fixtures/copy_leftovers_pin.json` was made from the merge base's code (not from flag values on this branch)."""
import contextlib, io, json, os, re, hashlib, unittest
import track_base as tb
import findings_base as fb
import monthly_base as mb
import findings, freemium, monthly, monthly_copy, server

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(os.path.dirname(HERE), "site")
PIN = json.load(open(os.path.join(HERE, "fixtures", "copy_leftovers_pin.json")))
PATHS = ["/for/plumbers", "/city", "/city/dentists-austin-tx", "/ai-answers/phoenix-az"]


def site_file(name):
    with open(os.path.join(SITE, name), "rb") as fh:
        return fh.read()


def render(name):
    return server.render_page(site_file(name)).decode()


class WithEnv(unittest.TestCase):
    def setUp(self):
        saved = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(saved)))
        for k in ("AIVIS_BUYER_EMAIL", "AVC_MONTHLY", "AIVIS_MONTHLY_PORTAL_URL", "AVC_TRACK", "AVC_FREEMIUM_UI",
                  "AIVIS_PREVIEW", "AIVIS_REDIRECT_TO"):
            os.environ.pop(k, None)


# ---------------------------------------------------------------- C2
class ThanksCopy(WithEnv):
    NEW = ("Your AI Visibility Check report appears on a private page within 2 business days after payment and completed intake."
           " Keep the link to that page; if you lose it, email {} from the address you ordered with and we will send it again.")

    def test_flag_off_has_the_new_sentence_with_the_real_address(self):
        from site_config import SUPPORT_EMAIL
        t = render("thanks.html")
        self.assertIn(self.NEW.format(SUPPORT_EMAIL), t)
        self.assertNotIn("{{SUPPORT_EMAIL}}", t)
        self.assertNotIn("When it is ready we also email you", t)

    def test_buyer_email_on_adds_the_ready_email_right_after_completed_intake(self):
        os.environ["AIVIS_BUYER_EMAIL"] = "1"
        t = render("thanks.html")
        self.assertIn("completed intake. When it is ready we also email you the link and the PDF. Keep the link to that page;", t)

    def test_the_old_words_exist_nowhere(self):
        needle = "we email nothing automatically"
        for dirpath, _, files in os.walk(SITE):
            for f in files:
                if f.endswith((".html", ".py", ".js", ".txt", ".json", ".md")):
                    with open(os.path.join(dirpath, f), encoding="utf-8", errors="ignore") as fh:
                        self.assertNotIn(needle, fh.read(), f)


class ThanksOnlyEmail(tb.TrackCase):
    """The ready-email sentence is for thanks.html only: the same words sit in the price card and the generated pages."""
    SENT = "we also email you"

    def page(self, path):
        st, body, _ = self.raw("GET", path)
        self.assertEqual(st, 200, path)
        return body.decode()

    def test_flag_on_only_the_thanks_page_gets_it_once(self):
        os.environ["AIVIS_BUYER_EMAIL"] = "1"
        for path in ("/", "/more.html", "/for/plumbers"):
            self.assertNotIn(self.SENT, self.page(path), path)
        self.assertEqual(self.page("/thanks.html").count(self.SENT), 1)

    def test_flag_off_no_page_has_it(self):
        os.environ.pop("AIVIS_BUYER_EMAIL", None)
        for path in ("/", "/more.html", "/for/plumbers", "/thanks.html"):
            self.assertNotIn(self.SENT, self.page(path), path)


# ---------------------------------------------------------------- C3
class TermsMonthly(WithEnv):
    def test_flag_off_removes_the_sentence_and_leaves_no_double_space(self):
        t = render("terms.html")
        self.assertNotIn("renews until you cancel", t)
        self.assertNotIn("The monthly plan renews", t)
        self.assertIn("Payment is due in advance through the method shown at checkout (Polar). Refunds follow the refund policy.", t)

    def test_flag_on_with_a_portal_url(self):
        from site_config import SUPPORT_EMAIL
        os.environ.update({"AVC_MONTHLY": "1", "AIVIS_MONTHLY_PORTAL_URL": "https://polar.sh/acme/portal"})
        t = render("terms.html")
        self.assertIn("The monthly plan renews each month until you cancel. You can cancel from your plan page "
                      f"or by emailing {SUPPORT_EMAIL} from the address you ordered with; cancelling stops the next payment and the current month's report stays.", t)
        self.assertNotIn("until you cancel by email", t)

    def test_flag_on_without_a_valid_portal_url_says_email_only(self):
        from site_config import SUPPORT_EMAIL
        for url in (None, "https://evil.example/portal", "http://polar.sh/x"):
            os.environ["AVC_MONTHLY"] = "1"
            os.environ.pop("AIVIS_MONTHLY_PORTAL_URL", None)
            if url:
                os.environ["AIVIS_MONTHLY_PORTAL_URL"] = url
            t = render("terms.html")
            self.assertIn(f"You can cancel by emailing {SUPPORT_EMAIL} from the address you ordered with (or from the link in your Polar "
                          "receipt); cancelling stops the next payment", t, url)
            self.assertNotIn("link on your plan page", t)


# ---------------------------------------------------------------- C5
def swap_anchors():
    """Every byte string that render_page, freemium.privacy_page and track_page look for in refunds.html / privacy.html."""
    mc = monthly_copy
    return {"refunds.html": [server.REFUND_SUBSTITUTE_GROUNDED, mc.REFUNDS_PARA_ANCHOR, mc.REFUNDS_SECTION_ANCHOR],
            "privacy.html": [freemium.PRIVACY_ANCHOR, server.PRIVACY_ANCHOR, mc.PRIVACY_PARA_ANCHOR],
            "terms.html": [server.TERMS_MONTHLY, mc.TERMS_SERVICE_ANCHOR, mc.TERMS_SECTION_ANCHOR],
            "thanks.html": [mc.THANKS_ANCHOR, server.THANKS_EMAIL_ANCHOR],
            "index.html": [mc.INDEX_ANCHOR],
            "more.html": [mc.MORE_ANCHOR]}


def missing_anchors(read):
    out = []
    for name, anchors in swap_anchors().items():
        raw = read(name)
        for a in anchors:
            i = raw.find(a)
            if i < 0 or (name == "privacy.html" and a in (freemium.PRIVACY_ANCHOR, server.PRIVACY_ANCHOR) and raw.find(b"</ul>", i) < 0):
                out.append((name, a))
    return out


class SwapAnchors(unittest.TestCase):
    def test_every_anchor_is_in_the_file(self):
        self.assertEqual(missing_anchors(site_file), [])

    def test_the_guard_fails_when_an_anchor_is_removed(self):
        for name, anchors in swap_anchors().items():
            for a in anchors:
                edited = lambda n, a=a, name=name: site_file(n).replace(a, b"") if n == name else site_file(n)
                self.assertIn((name, a), missing_anchors(edited))

    def test_the_comment_is_in_both_files(self):
        for n in ("refunds.html", "privacy.html"):
            raw = site_file(n)
            self.assertIn(b"<!-- Live text differs from this file: server.render_page swaps sentences at serve time", raw)
            self.assertLess(raw.find(b"<!-- Live text"), raw.find(b"</body>"))
            self.assertEqual(raw.find(b"<body>\n<!-- Live text") > 0, True)


# ---------------------------------------------------------------- R2
class GeneratedPageRef(tb.TrackCase):
    def get(self, path):
        st, body, hd = self.raw("GET", path)
        self.assertEqual(st, 200, path)
        return body, hd

    def pin(self, mode, path, body, hd):
        p = PIN[f"{mode} {path}"]
        body = body.replace(f"127.0.0.1:{self.port}".encode(), b"ORIGIN").replace(f"127.0.0.1%3A{self.port}".encode(), b"ORIGIN")     # the test server's port changes per run
        self.assertEqual(hashlib.sha256(body).hexdigest(), p["sha256"], f"{mode} {path} body")
        self.assertEqual(hd.get("Cache-Control"), p["cache_control"], f"{mode} {path} headers")

    def test_a_valid_ref_goes_on_every_go_link_and_the_page_is_no_store(self):
        for path in PATHS:
            body, hd = self.get(path + "?ref=abc")
            links = re.findall(rb'/go/[A-Za-z0-9]+(?:\?[^"\']*)?', body)
            for l in links:
                self.assertTrue(l.endswith(b"?ref=abc"), (path, l))
            self.assertEqual(hd.get("Cache-Control"), "no-store", path)
        self.assertTrue(re.search(rb"/go/[A-Za-z0-9]+\?ref=abc", self.get("/for/plumbers?ref=abc")[0]))
        self.assertTrue(re.search(rb"/go/[A-Za-z0-9]+\?ref=abc", self.get("/city/dentists-austin-tx?ref=abc")[0]))

    def test_no_ref_or_an_invalid_ref_is_as_on_the_merge_base(self):
        for path in PATHS:
            for q in ("", "?ref=a%22%3E", "?ref=" + "a" * 40):
                self.pin("on", path, *self.get(path + q))

    def test_track_off_is_as_on_the_merge_base_with_or_without_a_ref(self):
        os.environ.pop("AVC_TRACK")
        for path in PATHS:
            for q in ("", "?ref=abc"):
                self.pin("off", path, *self.get(path + q))
        self.pin("off", "/city", *self.get("/city?ref=abc"))

    def test_a_ref_is_never_served_to_the_next_visitor(self):
        self.get("/for/plumbers?ref=abc")
        body, hd = self.get("/for/plumbers")
        self.assertNotIn(b"ref=abc", body)
        self.assertEqual(hd.get("Cache-Control"), "public, max-age=3600")


# ---------------------------------------------------------------- F1
class OneAppScript(tb.TrackCase):
    def test_the_old_copy_is_gone_and_the_gate_file_exists(self):
        self.assertFalse(os.path.exists(os.path.join(SITE, "freemium-app.js")))
        self.assertTrue(os.path.exists(os.path.join(SITE, "assets", "freemium-gate.js")))
        self.assertEqual(self.raw("GET", "/freemium-app.js")[0], 404)

    def test_flag_off_app_js_equals_the_merge_base(self):
        os.environ.pop("AVC_FREEMIUM_UI", None)
        st, body, hd = self.raw("GET", "/assets/app.js")
        self.assertEqual(hashlib.sha256(body).hexdigest(), PIN["assets/app.js"]["sha256"])
        self.assertEqual(hashlib.sha256(site_file("assets/app.js")).hexdigest(), PIN["assets/app.js"]["sha256"])
        self.assertEqual(hd.get("Cache-Control"), PIN["assets/app.js"]["cache_control"])

    def test_flag_on_is_app_js_newline_gate(self):
        os.environ["AVC_FREEMIUM_UI"] = "1"
        st, body, hd = self.raw("GET", "/assets/app.js")
        self.assertEqual(body, site_file("assets/app.js") + b"\n" + site_file("assets/freemium-gate.js"))
        self.assertEqual(hd["Content-Type"], "text/javascript; charset=utf-8")

    def test_no_function_is_defined_in_both_files(self):
        def names(b):
            return set(re.findall(rb"\bfunction\s+([A-Za-z_$][\w$]*)", b))
        both = names(site_file("assets/app.js")) & names(site_file("assets/freemium-gate.js"))
        self.assertEqual(both, set())


# ---------------------------------------------------------------- F2
class BouncedRetention(fb.FindingsCase):
    DAY = 86400
    KEY = lambda self, i: findings._key(f"Mark Biz {i}", "Austin, TX", "plumber")

    def mark(self, i, reason, age_days, date=None):
        at = date if date is not None else findings.now_iso(self.now - age_days * self.DAY)
        self.store.put(f"findings/supp/{self.KEY(i)}.json", {"suppressed_at": at, "reason": reason}, overwrite=True)

    def exists(self, i):
        return self.store.get(f"findings/supp/{self.KEY(i)}.json")[0] is not None

    def files(self):
        return sorted(self.store.list_prefix("findings/supp/"))

    def snapshot(self):
        return {p: self.store.get(p)[0] for p in self.files()}

    def fill(self):
        self.mark(0, "bounced", 364)           # just inside
        self.mark(1, "bounced", 366)           # just past
        for n, r in enumerate(("unsubscribed", "manual", "replied"), start=2):
            self.mark(n, r, 4000)              # very old, never deleted
        self.mark(5, "bounced", 0, date="")    # no date: kept
        self.mark(6, "bounced", 0, date="not a date")

    def test_switch_off_deletes_nothing_and_writes_nothing(self):
        self.fill()
        before = self.snapshot()
        self.assertEqual(findings.purge(self.store), 0)
        os.environ["AVC_SUPPRESS_RETENTION"] = "true"       # only the exact value 1 counts
        findings.purge(self.store)
        self.assertEqual(self.snapshot(), before)

    def test_switch_on_deletes_only_expired_bounced_marks(self):
        self.fill()
        os.environ["AVC_SUPPRESS_RETENTION"] = "1"
        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            findings.purge(self.store)
        self.assertEqual([self.exists(i) for i in range(7)], [True, False, True, True, True, True, True])
        again = self.snapshot()
        with contextlib.redirect_stderr(io.StringIO()):
            findings.purge(self.store)
        self.assertEqual(self.snapshot(), again)             # idempotent
        log = buf.getvalue()
        self.assertIn("deleted 1 bounced", log)
        self.assertIn("kept 2 without a date", log)
        for i in range(7):
            self.assertNotIn(self.KEY(i), log)

    def test_a_re_added_lead_is_free_when_its_mark_expired_and_suppressed_when_kept(self):
        os.environ["AVC_SUPPRESS_RETENTION"] = "1"
        for i, reason in ((0, "bounced"), (1, "replied")):
            rec = self.make_ready(i)
            findings.suppress(self.store, rec["lead_id"], reason)
            findings.delete(self.store, rec["lead_id"])
        self.now += 366 * self.DAY
        with contextlib.redirect_stderr(io.StringIO()):
            findings.purge(self.store)
        again = {i: findings.record_for(self.store, self.intake([fb.lead(i)])[0]["lead_id"]) for i in (0, 1)}
        self.assertFalse(again[0].get("suppressed_at"))
        self.assertTrue(again[1].get("suppressed_at"))

    def test_the_switch_is_read_once_per_run(self):
        self.fill()
        os.environ["AVC_SUPPRESS_RETENTION"] = "1"
        calls = []
        real = findings.retention_on
        findings.retention_on = lambda: calls.append(1) or real()
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                findings.purge_marks(self.store)
        finally:
            findings.retention_on = real
        self.assertEqual(len(calls), 1)


# ---------------------------------------------------------------- B1
class OrderDate(mb.MonthlyBase):
    def test_no_date_means_no_order_id_and_no_clock(self):
        self.assertIsNone(monthly._order_date({}, {}))
        self.assertEqual(monthly.cycle_order_id({}, {}, "pol_x"), "")
        self.assertEqual(monthly.cycle_order_id({"created_at": "2026-12-08T10:00:00Z"}, {}, "pol_x")[:11], "ORD-261208-")
        import inspect
        body = inspect.getsource(monthly._order_date)
        self.assertNotRegex(body.split('"""', 2)[2], r"today\(\)|now\(\)|utcnow\(\)")

    def test_a_payment_without_a_date_is_not_matched_and_two_days_agree(self):
        self.first_cycle()
        results = []
        for day in (8, 9):
            self.utc = self.utc.replace(day=day)
            d = {"id": "pol_nodate", "subscription_id": mb.SUB, "billing_reason": "subscription_cycle"}
            res = monthly.paid(self.store(), d, {"type": "monthly", "billing_reason": "subscription_cycle"}, "pol_nodate", "")
            results.append(res)
        self.assertEqual(results[0], {"status": "unmatched"})
        self.assertEqual(results[0], results[1])
        self.assertEqual(len(self.sub_orders()), 1)           # no order written
        alerts = [t for t in self.texts() if "payment has no date; not matched" in t]
        self.assertEqual(len(alerts), 2)                       # the same alert on each run, nothing else changed
        self.assertEqual(len(self.engine_calls), 1)


# ---------------------------------------------------------------- B2
class RefundsFlagOff(mb.MonthlyBase):
    def tree(self):
        out = {}
        root = server.LOCAL_ORDERS
        for dp, _, fs in os.walk(root):
            for f in fs:
                rel = os.path.relpath(os.path.join(dp, f), root)
                if not rel.startswith("events"):
                    with open(os.path.join(dp, f), "rb") as fh:
                        out[rel] = fh.read()
        return out

    def test_a_cycle_made_while_on_is_refunded_after_the_flag_is_turned_off(self):
        self.first_cycle()
        self.hook(self.mbody("pol_m2", reason="subscription_cycle"), "evt-m2")
        o2 = self.sub_orders()[1]
        os.environ.pop("AVC_MONTHLY")
        calls = len(self.engine_calls)
        code, res = self.refund("pol_m2")
        self.assertEqual((code, res["status"], res["order_id"]), (200, "refunded", o2["order_id"]))
        self.assertEqual(self.store().get(f"orders/{o2['order_id']}.json")[0]["status"], "refunded")
        task = self.store().get(f"refund_tasks/{o2['order_id']}.json")[0]
        if task is not None:
            self.assertEqual(task.get("state"), "refunded")
        self.assertEqual([c["state"] for c in self.sub()["cycles"]], ["paid", "refunded"])
        n = len([t for t in self.texts() if f"Order {o2['order_id']}: refunded" in t])
        self.assertEqual(n, 1)
        before = self.tree()
        self.refund("pol_m2", "again")
        self.assertEqual(self.tree(), before)
        self.assertEqual(len([t for t in self.texts() if f"Order {o2['order_id']}: refunded" in t]), 1)
        self.assertEqual(len(self.engine_calls), calls)

    def test_flag_off_with_no_monthly_record_changes_no_stored_file(self):
        os.environ.pop("AVC_MONTHLY")
        self.intake()
        before = self.tree()
        self.assertEqual(self.refund("pol_unknown")[1], {"status": "ignored"})
        self.assertEqual(self.tree(), before)


if __name__ == "__main__":
    unittest.main()
