import json, os
from tests.base import Base, CostScanner, NoNetwork, app, config, crm_mod, scan, service, st


class TestFormAndAction(Base):
    def test_1_form_submit_stubbed(self):                       # test 1
        status, page = self.post_form()
        html = page.body.decode()
        self.assertEqual(status, 200)
        self.assertEqual(html.count("<p>Named</p>"), 2)
        self.assertIn("answers vary", html.lower())
        self.assertIn("Bright Marketing", html); self.assertIn("#112233", html)
        self.assertEqual(len(self.crm.names("note")), 1)
        self.assertEqual(self.crm.names("tag")[0][2], "audit-lead")
        self.assertIn("Score: 100", self.crm.names("note")[0][2]); self.assertIn("/r/", self.crm.names("note")[0][2])
        self.assertIn("100 | https://audit.example/r/", self.crm.names("field")[0][3])
        hook = self.crm.names("webhook")[0][2]
        self.assertEqual((hook["email"], hook["business"], hook["score"]), ("lead@example.com", "Bright Smile Dental", 100))
        self.assertTrue(hook["report_url"].startswith("https://audit.example/r/"))
        self.assertEqual(len(self.crm.names("event")), 1)
        self.assertEqual(self.crm.names("event")[0][1]["event"], "report_ready")

    def test_1_not_named_shows_who_is(self):
        _, page = self.post_form(business="Zed Teeth Studio")
        html = page.body.decode()
        self.assertIn("Not named", html); self.assertIn("Named instead", html); self.assertIn("Bright Smile Dental", html)
        self.assertIn("Score: 0", html)

    def test_1_visitor_email_not_stored(self):
        self.post_form()
        dump = " ".join(str(tuple(r)) for r in self.store.db.execute("SELECT * FROM scans"))
        self.assertNotIn("lead@example.com", dump)

    def test_2_workflow_action_stubbed(self):                   # test 2
        status, out = self.action()
        self.assertEqual(status, 200)
        self.assertEqual(out["score"], 100)
        self.assertEqual(len(self.crm.names("get_contact")), 1)
        self.assertEqual(len(self.crm.names("note")), 1); self.assertEqual(len(self.crm.names("tag")), 1)
        self.assertEqual(len(self.crm.names("upsert")), 0)      # writes to the contact it was given
        self.assertEqual(len(self.crm.names("webhook")), 0)
        self.assertEqual(len(self.crm.names("event")), 1)
        self.assertEqual(len(self.crm.names("charge")), 1)

    def test_2_action_needs_business_or_website(self):
        self.crm.contact["business"] = ""
        status, out = self.action()
        self.assertEqual(status, 422)
        self.assertEqual(self.crm.names("charge") + self.crm.names("event") + self.crm.names("note"), [])
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM scans").fetchone()[0], 0)

    def test_2_action_auth(self):
        self.assertEqual(app.route("POST", "/action/run", {}, {}, b"{}", None)[0], 401)
        os.environ["AUDIT_ACTION_SECRET"] = ""
        self.assertEqual(self.action()[0], 503)

    def test_invalid_form_does_no_work(self):
        self.assertEqual(self.post_form(email="nope")[0], 422)
        self.assertEqual(self.post_form(business="", website="")[0], 422)
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM scans").fetchone()[0], 0)


class TestFailures(NoNetwork, Base):
    def assert_nothing_happened(self):
        for n in ("charge", "event", "note", "tag", "webhook"):
            self.assertEqual(self.crm.names(n), [], n)

    def test_3_stub_error_scan(self):                           # test 3
        out = service.run_scan(self.store, self.crm, "inst1", "form", {"business": "X", "email": "a@b.co", "category": "dentist"},
                               ip="9.9.9.9", scanner=scan.StoredScanner(fail=True))
        self.assertFalse(out["ok"]); self.assertEqual(out["status"], 502)
        self.assertNotIn("score", out)
        self.assert_nothing_happened()
        self.assertEqual(self.store.usage("inst1", st.now())["day"], 0)

    def test_3_unreadable_answers_file(self):
        os.environ["AUDIT_STORED_ANSWERS"] = "/nonexistent.json"
        status, page = self.post_form()
        self.assertEqual(status, 502)
        self.assertNotIn("Score", page.body.decode())
        self.assert_nothing_happened()

    def test_3_delivery_failure_is_not_success(self):
        self.crm.fail = {"note", "webhook"}
        status, page = self.post_form()
        self.assertEqual(status, 502)
        self.assertEqual(self.crm.names("charge"), []); self.assertEqual(self.crm.names("event"), [])
        self.assertNotIn("Score", page.body.decode())

    def test_3_report_of_failed_scan_is_not_served(self):
        self.crm.fail = {"note", "webhook"}
        self.post_form()
        sid = self.store.db.execute("SELECT id FROM scans").fetchone()[0]
        self.assertEqual(app.route("GET", f"/r/{sid}", {"k": [""]}, {}, b"", None)[0], 404)

    def test_live_ai_refused(self):
        os.environ["AUDIT_LIVE_AI"] = "1"
        with self.assertRaises(scan.ScanError) as cm:
            scan.make_scanner()
        self.assertEqual(str(cm.exception), "live_ai_not_configured")      # Part 2: the code says "no key", not "not approved"
        self.assertEqual(self.post_form()[0], 502)
        self.assert_nothing_happened()


class TestLimits(Base):
    def blocked(self, res, word):
        status, page = res
        self.assertEqual(status, 429)
        self.assertIn(word, page.body.decode())
        self.assertNotIn("Score", page.body.decode())

    def test_4_per_ip_limit(self):                              # test 4
        os.environ["AUDIT_IP_DAILY"] = "2"
        for i in range(2):
            self.assertEqual(self.post_form(email=f"a{i}@x.co")[0], 200)
        charges = len(self.crm.names("charge"))
        self.blocked(self.post_form(email="a9@x.co"), "this connection")
        self.assertEqual(len(self.crm.names("charge")), charges)
        self.assertEqual(self.post_form(email="a9@x.co", ip="5.5.5.5")[0], 200)        # another IP is fine

    def test_4_per_visitor_limit(self):
        os.environ["AUDIT_VISITOR_DAILY"] = "1"
        self.assertEqual(self.post_form(ip="1.1.1.1")[0], 200)
        self.blocked(self.post_form(ip="2.2.2.2"), "this email")
        self.assertEqual(len(self.crm.names("charge")), 1)
        self.assertEqual(self.post_form(email="Lead@Example.com", ip="3.3.3.3")[0], 429)   # same visitor, other spelling

    def test_4_failed_attempts_count_against_ip(self):
        os.environ["AUDIT_IP_DAILY"] = "1"
        service.run_scan(self.store, self.crm, "inst1", "form", {"business": "X", "email": "a@b.co"}, ip="7.7.7.7", scanner=scan.StoredScanner(fail=True))
        self.blocked(self.post_form(ip="7.7.7.7"), "this connection")

    def test_forwarded_header_ignored_unless_trusted(self):
        class Hd:
            headers = {"X-Forwarded-For": "6.6.6.6, 8.8.8.8"}
            client_address = ("10.0.0.1", 1)
        self.assertEqual(app.client_ip(Hd), "10.0.0.1")
        os.environ["AUDIT_TRUST_PROXY"] = "1"
        self.assertEqual(app.client_ip(Hd), "8.8.8.8")

    def test_5_installer_monthly_cap(self):                     # test 5
        self.store.put_installer(id="inst1", brand="B", questions=[], day_cap=10, month_cap=2, usage_token_hash=st.h("usagekey", "usage"))
        for i in range(2):
            self.assertEqual(self.post_form(email=f"m{i}@x.co")[0], 200)
        self.blocked(self.post_form(email="m9@x.co"), "monthly limit")
        self.assertEqual(len(self.crm.names("charge")), 2); self.assertEqual(len(self.crm.names("event")), 2)
        self.assertEqual(self.action()[0], 429)                  # the action is stopped the same way
        self.assertEqual(len(self.crm.names("charge")), 2)

    def test_5_installer_daily_cap(self):
        self.store.put_installer(id="inst1", brand="B", questions=[], day_cap=1, month_cap=50)
        self.assertEqual(self.post_form(email="d1@x.co")[0], 200)
        self.blocked(self.post_form(email="d2@x.co"), "daily limit")

    def test_5_installer_cap_cannot_exceed_app_ceiling(self):
        os.environ["AUDIT_MAX_MONTH_CAP"] = "1"
        self.store.put_installer(id="inst1", brand="B", questions=[], day_cap=99, month_cap=9999)
        self.assertEqual(self.post_form(email="e1@x.co")[0], 200)
        self.blocked(self.post_form(email="e2@x.co"), "monthly limit")

    def test_5_global_spend_cap_stops_paid_work(self):          # test 5
        os.environ.update({"AUDIT_GLOBAL_SPEND_CAP_USD": "0.05", "AUDIT_COST_PER_SCAN_USD": "0.02"})
        sc = lambda: CostScanner(0.02)
        run = lambda i: service.run_scan(self.store, self.crm, "inst1", "form", {"business": "Bright Smile Dental", "email": f"g{i}@x.co", "category": "dentist"}, ip=f"4.4.4.{i}", scanner=sc())
        self.assertTrue(run(1)["ok"]); self.assertTrue(run(2)["ok"])
        third = run(3)                                           # 0.04 spent + 0.02 reserved > 0.05
        self.assertFalse(third["ok"]); self.assertEqual(third["code"], "global_cap")
        self.assertEqual(len(self.crm.names("charge")), 2); self.assertEqual(len(self.crm.names("event")), 2)
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM scans WHERE status='started'").fetchone()[0], 0)

    def test_5_global_cap_counts_all_installers(self):
        os.environ.update({"AUDIT_GLOBAL_SPEND_CAP_USD": "0.04", "AUDIT_COST_PER_SCAN_USD": "0.02"})
        self.store.put_installer(id="inst2", brand="Other", questions=[])
        ok = service.run_scan(self.store, self.crm, "inst2", "form", {"business": "Bright Smile Dental", "email": "o@x.co"}, scanner=CostScanner(0.04))
        self.assertTrue(ok["ok"])
        self.assertEqual(self.post_form()[0], 429)

    def test_5_installer_sees_usage_versus_cap(self):
        self.store.put_installer(id="inst1", brand="B", questions=[], day_cap=5, month_cap=7, usage_token_hash=st.h("usagekey", "usage"))
        self.post_form(email="u1@x.co")
        status, body = app.route("GET", "/usage/inst1", {"k": ["usagekey"]}, {}, b"", None)
        self.assertEqual((status, body["day"], body["month"]), (200, {"used": 1, "cap": 5}, {"used": 1, "cap": 7}))
        self.assertEqual(app.route("GET", "/usage/inst1", {"k": ["wrong"]}, {}, b"", None)[0], 404)


class TestBilling(Base):
    def test_6_one_charge_per_successful_scan(self):            # test 6
        self.post_form()
        ch = self.crm.names("charge")
        self.assertEqual(len(ch), 1)
        sid = self.store.db.execute("SELECT id FROM scans").fetchone()[0]
        p = ch[0][1]
        self.assertEqual((p["eventId"], p["units"], p["meterId"], p["appId"], p["locationId"]), (sid, 1, "meter1", "app1", "inst1"))
        self.assertNotIn("price", p)                             # the meter's own price applies unless configured
        self.assertEqual(service.retry_pending_charges(self.store, self.crm), 0)
        self.assertEqual(len(self.crm.names("charge")), 1)

    def test_6_price_is_configurable(self):
        os.environ["AUDIT_PRICE_USD"] = "0.5"
        self.post_form()
        self.assertEqual(self.crm.names("charge")[0][1]["price"], 0.5)

    def test_6_live_billing_off_by_default(self):
        os.environ.pop("AUDIT_LIVE_BILLING")
        self.assertFalse(config.get()["LIVE_BILLING"]); self.assertFalse(config.get()["LIVE_AI"])
        self.assertEqual(self.post_form()[0], 200)
        self.assertEqual(self.crm.names("charge"), [])
        self.assertEqual(self.store.db.execute("SELECT charge_status FROM scans").fetchone()[0], "disabled")

    def test_6_failed_charge_is_retried_without_double_charge(self):
        self.crm.fail = {"charge"}
        self.assertEqual(self.post_form()[0], 200)
        self.assertEqual(self.store.db.execute("SELECT charge_status FROM scans").fetchone()[0], "pending")
        self.crm.fail = set()
        self.assertEqual(service.retry_pending_charges(self.store, self.crm), 1)
        self.assertEqual(service.retry_pending_charges(self.store, self.crm), 0)
        self.assertEqual([c[1]["eventId"] for c in self.crm.names("charge")][0], [c[1]["eventId"] for c in self.crm.names("charge")][-1])

    def test_a_crash_between_done_and_charge_still_leaves_the_charge_pending_for_retry(self):
        os.environ.update({"AUDIT_LIVE_BILLING": "1", "AUDIT_APP_ID": "app", "AUDIT_METER_ID": "m"})
        orig = service._charge
        def boom(*a, **k):
            raise RuntimeError("crash")
        service._charge = boom
        try:
            with self.assertRaises(RuntimeError):
                self.post_form()
        finally:
            service._charge = orig
        row = self.store.db.execute("SELECT status, charge_status FROM scans").fetchone()
        self.assertEqual(tuple(row), ("done", "pending"))
        self.assertEqual(service.retry_pending_charges(self.store, self.crm), 1)
        self.assertEqual(len(self.crm.names("charge")), 1)

    def test_4_event_fires_once_even_if_called_again(self):
        self.post_form()
        sid = self.store.db.execute("SELECT id FROM scans").fetchone()[0]
        service._event(self.store, self.crm, self.store.installer("inst1"), sid, config.get(), {})
        self.assertEqual(len(self.crm.names("event")), 1)


class TestSafety(Base):
    def test_report_page_needs_token(self):
        self.post_form()
        sid, tok = self.store.db.execute("SELECT id, report_token FROM scans").fetchone()
        self.assertEqual(app.route("GET", f"/r/{sid}", {"k": ["bad"]}, {}, b"", None)[0], 404)
        status, page = app.route("GET", f"/r/{sid}", {"k": [tok]}, {}, b"", None)
        self.assertEqual(status, 200); self.assertIn("answers vary", page.body.decode().lower())

    def test_html_is_escaped_and_styles_validated(self):
        self.store.put_installer(id="inst1", brand="<script>x</script>", colour="red;}</style><script>", accent="#zzzzzz",
                                 logo_url='https://x/"onerror=1', questions=[])
        html = app.route("GET", "/f/inst1", {}, {}, b"", None)[1].body.decode()
        self.assertNotIn("<script>", html); self.assertNotIn("onerror", html); self.assertNotIn("red;}", html)
        self.assertIn("&lt;script&gt;", html)
        _, page = self.post_form(business="<b>Evil</b>")
        self.assertNotIn("<b>Evil</b>", page.body.decode())

    def test_webhook_guard(self):
        pub = lambda *a, **k: [(0, 0, 0, "", ("93.184.216.34", 443))]
        priv = lambda *a, **k: [(0, 0, 0, "", ("10.0.0.5", 443))]
        self.assertTrue(crm_mod.webhook_allowed("https://hooks.example/x", pub))
        self.assertFalse(crm_mod.webhook_allowed("http://hooks.example/x", pub))
        self.assertFalse(crm_mod.webhook_allowed("https://hooks.example/x", priv))
        self.assertFalse(crm_mod.webhook_allowed("https://u:p@hooks.example/x", pub))
        self.assertFalse(crm_mod.webhook_allowed("https://127.0.0.1/x", lambda *a, **k: [(0, 0, 0, "", ("127.0.0.1", 443))]))

    def test_real_crm_needs_install(self):
        c = crm_mod.CRM(lambda i: None, transport=lambda *a: self.fail("network"))
        with self.assertRaises(crm_mod.CRMError):
            c.add_note("inst1", "c1", "x")

    def test_http_smoke(self):
        import threading, urllib.request
        httpd = app.http.server.ThreadingHTTPServer(("127.0.0.1", 0), app.H)
        threading.Thread(target=lambda: httpd.serve_forever(poll_interval=0.05), daemon=True).start()
        try:
            r = urllib.request.urlopen(f"http://127.0.0.1:{httpd.server_address[1]}/f/inst1")
            self.assertEqual(r.status, 200); self.assertIn("default-src 'none'", r.headers["Content-Security-Policy"])
            os.environ["AUDIT_CRON_SECRET"] = "cr0n-smoke"
            req = urllib.request.Request(f"http://127.0.0.1:{httpd.server_address[1]}/health", headers={"Authorization": "Bearer cr0n-smoke"})
            self.assertEqual(json.loads(urllib.request.urlopen(req).read())["live_ai"], False)
        finally:
            httpd.shutdown(); httpd.server_close()
