"""Scheduler (issue 268, C2): token renewal without traffic, bounded charge retry, one operator notice, single instance, token-free status.
Mocked HighLevel, a moved clock, no sleeps."""
import json, os, tempfile, threading, time, unittest
from unittest import mock

import scheduler, service, store as st
from tests.test_install import CLIENT_SECRET, SETUP_SECRET, TOKEN_KEY, InstallBase, Transport, app, crm_mod, install

SECRET = "cron-very-secret"
TICK = 300


class ChargeTransport(Transport):
    """Charges fail while `charge_ok` is False."""
    def __init__(self):
        super().__init__()
        self.charge_ok = False

    def __call__(self, method, url, headers, body):
        if url.endswith("/marketplace/billing/charges"):
            self.calls.append((method, url[len(crm_mod.API):], headers.get("Authorization"), body))
            return (200, {}) if self.charge_ok else (500, {})
        return super().__call__(method, url, headers, body)

    def charges(self):
        return [c for c in self.calls if c[1] == "/marketplace/billing/charges"]


class SchedBase(InstallBase):
    def setUp(self):
        super().setUp()
        self.now[0] = time.time()                                 # scans are stamped with the real time; keep the moved clock beside it
        os.environ["AUDIT_CRON_SECRET"] = SECRET
        self.transport = ChargeTransport()
        self.crm = app.STATE["crm"] = crm_mod.CRM(self.installs.token, transport=self.transport)
        self.notices, self.opened = [], []

    def tearDown(self):
        for s in self.opened:
            s.close()
        super().tearDown()

    def tick(self, store=None, installs=None, **kw):
        return scheduler.tick(store or self.store, installs or self.installs, self.crm, self.now[0], notify=lambda u, p: self.notices.append((u, p)) or 204, **kw)

    def run_ticks(self, seconds, step=TICK, each=None):
        end = self.now[0] + seconds
        while self.now[0] < end:
            self.now[0] += step
            out = self.tick()
            if each:
                each(out)

    def file_store(self):
        """Switch the app to a database file (so a restart can be simulated)."""
        self.path = os.path.join(tempfile.mkdtemp(), "audit.db")
        self.restart(first=True)

    def restart(self, first=False):
        self.store.close()
        self.store = app.STATE["store"] = st.Store(self.path)
        self.installs = app.STATE["installs"] = install.Installs(self.store, http=self.hl, clock=lambda: self.now[0])
        self.crm = app.STATE["crm"] = crm_mod.CRM(self.installs.token, transport=self.transport)
        self.opened.append(self.store)
        return self.store

    def seed_installer(self, loc="locA"):
        self.store.put_installer(id=loc, brand="B", questions=["Who is the best dentist in Raleigh?"], tag="t")

    def pending_scan(self, loc="locA"):
        self.transport.charge_ok = False
        self.assertEqual(self.scan(loc)[0], 200)
        row = self.store.db.execute("SELECT id, charge_status FROM scans WHERE installer_id=?", (loc,)).fetchone()
        self.assertEqual(row["charge_status"], "pending")
        return row["id"]


class TestRefreshWithoutTraffic(SchedBase):
    def test_a_seven_day_run_renews_every_cycle_and_rotates_the_refresh_token(self):
        self.install_location("locA")
        self.seen_expired, ticks = [], []

        def check(out):
            ticks.append(out)
            if self.store.get_install("locA")["expires_at"] <= self.now[0]:
                self.seen_expired.append(self.now[0])
        self.run_ticks(7 * 86400, each=check)
        refreshes = [c[2]["refresh_token"] for c in self.hl.calls if c[2].get("grant_type") == "refresh_token"]
        self.assertEqual(self.seen_expired, [])
        self.assertEqual(self.installs.status("locA"), "connected")
        self.assertEqual(len(refreshes), len(set(refreshes)))                        # every refresh used the token the last one returned
        self.assertEqual(len(refreshes), sum(t["renewed"] for t in ticks))
        self.assertIn(len(refreshes), (6, 7, 8))                                     # about once a day (inside the last 10 minutes), zero visitor traffic
        self.assertEqual(self.transport.calls, [])
        self.assertTrue(all(t["ran"] and t["errors"] == 0 for t in ticks))

    def test_a_token_far_from_expiry_is_left_alone(self):
        os.environ["AUDIT_REFRESH_AHEAD"] = "3600"
        self.install_location("locA")
        n = len(self.hl.calls)
        self.run_ticks(3 * 3600)
        self.assertEqual(len(self.hl.calls), n)
        self.run_ticks(86400)                                                         # inside the last hour: renewed, and again a day later
        self.assertGreater(len(self.hl.calls), n)
        self.assertEqual(self.installs.status("locA"), "connected")


class TestFailedRenewal(SchedBase):
    def test_one_notice_and_everything_stops(self):
        os.environ["AUDIT_ALERT_WEBHOOK_URL"] = "https://alerts.example/hook"
        self.install_location("locA")
        self.install_location("locB")
        sid = self.pending_scan("locA")
        n_charges = len(self.transport.charges())
        self.hl.refresh_status = 400
        self.now[0] += 86400 - 400                                                   # the token is about to expire: the next tick renews it
        outs = []
        for _ in range(4):
            self.now[0] += TICK
            outs.append(self.tick())
        self.assertEqual([self.installs.status(l) for l in ("locA", "locB")], ["needs_reconnect"] * 2)
        self.assertEqual(outs[0]["failed"], 2)
        self.assertEqual(sorted(p["location_id"] for _u, p in self.notices), ["locA", "locB"])        # once per location, not once per tick
        self.assertTrue(all(p == {"event": "needs_reconnect", "location_id": p["location_id"]} and u == "https://alerts.example/hook" for u, p in self.notices))
        self.assertEqual(self.scan("locA", 5)[0], 503)
        self.transport.charge_ok = True
        self.now[0] += 3600
        self.tick()
        self.assertEqual(len(self.transport.charges()), n_charges)                    # no charge for a location that needs a reconnect
        self.assertEqual(self.store.scan(sid)["charge_status"], "pending")
        # reconnecting through OAuth clears the flag: the next failure notifies again
        self.install_location("locA")
        self.hl.refresh_status = 400
        self.now[0] += 86400 - 400
        self.tick()
        self.now[0] += TICK
        self.tick()
        self.assertEqual([p["location_id"] for _u, p in self.notices].count("locA"), 2)

    def test_no_notice_without_an_alert_url_but_the_flag_is_set(self):
        self.install_location("locA")
        self.hl.refresh_status = 400
        self.now[0] += 86400 - 400
        self.run_ticks(3 * TICK)
        self.assertEqual(self.notices, [])
        self.assertEqual(self.store.unnotified_reconnects(), [])

    def test_a_failing_notice_is_retried_until_delivered_and_then_once(self):
        os.environ["AUDIT_ALERT_WEBHOOK_URL"] = "https://alerts.example/hook"
        self.install_location("locA")
        self.hl.refresh_status = 400
        self.now[0] += 86400 - 400
        calls, up = [], []

        def flaky(u, p):
            calls.append(p)
            if not up:
                raise OSError("down")
            return 204
        for _ in range(3):
            self.now[0] += TICK
            out = scheduler.tick(self.store, self.installs, self.crm, self.now[0], notify=flaky)
            self.assertEqual(out["errors"], 0)
        self.assertLess(len(calls), 3)                                                # backs off, not every tick
        up.append(1)
        for _ in range(4):
            self.now[0] += 3600
            scheduler.tick(self.store, self.installs, self.crm, self.now[0], notify=flaky)
        n = len(calls)
        for _ in range(3):
            self.now[0] += 3600
            scheduler.tick(self.store, self.installs, self.crm, self.now[0], notify=flaky)
        self.assertEqual(len(calls), n)                                               # delivered: never again
        self.assertEqual(calls[-1], {"event": "needs_reconnect", "location_id": "locA"})

    def test_a_notice_is_dropped_after_the_try_limit(self):
        os.environ["AUDIT_ALERT_WEBHOOK_URL"] = "https://alerts.example/hook"
        self.install_location("locA")
        self.hl.refresh_status = 400
        self.now[0] += 86400 - 400
        calls = []

        def boom(u, p):
            calls.append(p)
            raise OSError("down")
        for _ in range(40):
            self.now[0] += 3600
            scheduler.tick(self.store, self.installs, self.crm, self.now[0], notify=boom)
        self.assertEqual(len(calls), scheduler.ALERT_MAX_TRIES)

    def test_the_notice_goes_through_netguard_and_refuses_a_non_https_url(self):
        os.environ["AUDIT_ALERT_WEBHOOK_URL"] = "http://alerts.example/hook"
        self.install_location("locA")
        self.hl.refresh_status = 400
        self.now[0] += 86400 - 100
        out = scheduler.tick(self.store, self.installs, self.crm, self.now[0])        # the real notifier: refuses http before any connection
        self.assertEqual((out["ran"], out["errors"]), (True, 0))


class TestAlertDeliveryStatus(SchedBase):
    """Round 2, item 1: an answer of 300 or more is a failed delivery, same path as an exception."""
    URL = "https://alerts.example/hook"

    def setUp(self):
        super().setUp()
        os.environ["AUDIT_ALERT_WEBHOOK_URL"] = self.URL
        self.store.enqueue_alert({"event": "needs_reconnect", "location_id": "locA"})
        self.sent = []

    def run_with(self, results, at):
        def notify(u, p):
            self.sent.append(at)
            r = results[min(len(self.sent) - 1, len(results) - 1)]
            if isinstance(r, Exception):
                raise r
            return r
        return scheduler.tick(self.store, self.installs, self.crm, at, notify=notify)

    def test_500_then_502_then_204_backs_off_then_is_done_and_not_sent_again(self):
        t = self.now[0]
        replies = [500, 502, 204]
        seq = iter(replies)
        sent = []

        def notify(u, p):
            sent.append(self.now[0])
            return next(seq)
        tick = lambda: scheduler.tick(self.store, self.installs, self.crm, self.now[0], notify=notify)
        tick()
        self.assertEqual(len(sent), 1)
        self.now[0] = t + 299
        tick()
        self.assertEqual(len(sent), 1)                                                # not before +5 min
        self.now[0] = t + 300
        tick()
        self.assertEqual(len(sent), 2)                                                # 502 -> next at +10 min
        self.now[0] = t + 300 + 599
        tick()
        self.assertEqual(len(sent), 2)
        self.now[0] = t + 300 + 600
        tick()
        self.assertEqual(len(sent), 3)                                                # 204 -> done
        for _ in range(5):
            self.now[0] += 7200
            tick()
        self.assertEqual(len(sent), 3)

    def test_a_3xx_is_a_failed_delivery_and_a_non_int_is_too(self):
        for bad in (301, 302, 308, None, "200", True):
            self.setUp()
            self.run_with([bad], self.now[0])
            row = self.store.db.execute("SELECT done, tries FROM alert_outbox ORDER BY id DESC LIMIT 1").fetchone()
            self.assertEqual((row["done"], row["tries"]), (0, 1), bad)
            self.store.db.execute("DELETE FROM alert_outbox")

    def test_2xx_is_delivered(self):
        for ok in (200, 201, 204, 299):
            self.store.db.execute("DELETE FROM alert_outbox")
            self.store.enqueue_alert({"event": "x"})
            self.run_with([ok], self.now[0])
            self.assertEqual(self.store.db.execute("SELECT done FROM alert_outbox").fetchone()["done"], 1, ok)

    def test_twelve_failures_drop_it_and_nothing_more_is_sent(self):
        for results in ([500], [OSError("down")], [302]):
            self.store.db.execute("DELETE FROM alert_outbox")
            self.store.enqueue_alert({"event": "x"})
            self.sent.clear()
            for _ in range(40):
                self.now[0] += 3600
                self.run_with(results, self.now[0])
            self.assertEqual(len(self.sent), scheduler.ALERT_MAX_TRIES, results)

    def test_the_log_carries_the_status_number_only(self):
        with self.assertLogs("audit.scheduler", "WARNING") as cm:
            self.run_with([503], self.now[0])
        self.assertIn("status 503", "\n".join(cm.output))

    def test_the_real_notifier_reads_the_status_from_post_json(self):
        import netguard
        from tests.test_netguard import PUB, Rig, answer
        for reply, done in ((b"HTTP/1.1 500 Oops\r\n\r\n", 0), (b"HTTP/1.1 302 Found\r\nLocation: https://x.example/\r\n\r\n", 0),
                            (b"HTTP/1.1 204 No Content\r\n\r\n", 1)):
            self.store.db.execute("DELETE FROM alert_outbox")
            self.store.enqueue_alert({"event": "needs_reconnect", "location_id": "locA"})
            rig = Rig(reply)
            defaults = (answer(PUB), rig.connector, rig.tls, 10)
            with mock.patch.object(netguard.post_json, "__defaults__", defaults):
                out = scheduler.tick(self.store, self.installs, self.crm, self.now[0])     # the default notifier, not a fake
            self.assertEqual(out["errors"], 0)
            self.assertEqual(len(rig.connects), 1)
            self.assertEqual(self.store.db.execute("SELECT done FROM alert_outbox").fetchone()["done"], done, reply)


class TestBoundedChargeRetry(SchedBase):
    def test_retried_every_15_minutes_for_7_days_then_stops_one_charge_per_scan(self):
        os.environ["AUDIT_CHARGE_MAX_TRIES"] = "5000"
        self.file_store()
        self.install_location("locA")
        sid = self.pending_scan("locA")
        t0, restarted = self.now[0], []

        def check(out):
            if not restarted and self.now[0] > t0 + 3 * 86400:                       # a restart in the middle changes nothing
                restarted.append(self.now[0])
                self.restart()
        self.run_ticks(8 * 86400, each=check)
        ch = self.transport.charges()
        self.assertEqual(len(restarted), 1)
        self.assertTrue(all(c[3]["eventId"] == sid for c in ch))                      # one charge per scan, every time
        tries = len(ch) - 1                                                          # the first charge was the scan's own
        self.assertIn(tries, (672, 673))
        row = self.store.scan(sid)
        self.assertEqual((row["charge_status"], row["charge_tries"]), ("pending", tries))

    def test_default_retries_cover_7_days_then_one_alert(self):
        os.environ["AUDIT_ALERT_WEBHOOK_URL"] = "https://alerts.example/hook"
        self.install_location("locA")
        sid = self.pending_scan("locA")
        self.run_ticks(6 * 86400)
        self.assertEqual(self.notices, [])
        self.assertGreater(self.store.scan(sid)["charge_tries"], 500)                # not stopped after about 25 hours
        self.run_ticks(3 * 86400)
        self.assertIn(self.store.scan(sid)["charge_tries"], (672, 673))
        self.assertEqual([p for _u, p in self.notices],
                         [{"event": "charge_unposted", "scan_id": sid, "location_id": "locA"}])      # once, however many ticks follow

    def test_a_charge_is_not_tried_more_often_than_every_15_minutes_and_posts_once(self):
        self.install_location("locA")
        sid = self.pending_scan("locA")
        for _ in range(3):                                                           # repeated ticks at the same moment: one try
            self.tick()
        self.assertEqual(len(self.transport.charges()), 2)
        self.run_ticks(3600)
        self.assertEqual(len(self.transport.charges()), 1 + 1 + 4)
        self.transport.charge_ok = True
        self.run_ticks(3600)
        self.assertEqual(self.store.scan(sid)["charge_status"], "posted")
        posted = len(self.transport.charges())
        self.run_ticks(86400)
        self.assertEqual(len(self.transport.charges()), posted)                       # posted: never again
        self.assertTrue(all(c[3]["eventId"] == sid for c in self.transport.charges()))

    def test_only_completed_scans_are_retried(self):
        self.install_location("locA")
        sid = self.pending_scan("locA")
        self.store.update(sid, status="failed")
        n = len(self.transport.charges())
        self.run_ticks(3600)
        self.assertEqual(len(self.transport.charges()), n)


class TestSingleInstance(SchedBase):
    def test_a_second_tick_while_one_runs_does_nothing_even_from_another_store(self):
        self.file_store()
        self.install_location("locA")
        started, release, results = threading.Event(), threading.Event(), {}
        orig = self.installs.refresh_due_report

        def slow(*a, **k):
            started.set()
            release.wait(10)
            return orig(*a, **k)
        self.installs.refresh_due_report = slow
        t = threading.Thread(target=lambda: results.update(first=self.tick()))
        t.start()
        self.assertTrue(started.wait(10))
        second = st.Store(self.path)
        self.opened.append(second)
        other = install.Installs(second, http=self.hl, clock=lambda: self.now[0])
        self.assertEqual(self.tick(), {"ran": False, "reason": "lease_held"})
        self.assertEqual(self.tick(store=second, installs=other), {"ran": False, "reason": "lease_held"})
        release.set()
        t.join(10)
        self.assertTrue(results["first"]["ran"])
        self.assertTrue(self.tick(store=second, installs=other)["ran"])               # released at the end

    def test_a_crashed_holder_loses_the_lease_after_ten_minutes(self):
        self.assertTrue(self.store.acquire_lease("tick", "dead", self.now[0], 600))
        self.assertFalse(self.store.acquire_lease("tick", "other", self.now[0] + 599, 600))
        self.assertEqual(self.tick(), {"ran": False, "reason": "lease_held"})
        self.now[0] += 601
        self.assertTrue(self.tick()["ran"])

    def test_threads_racing_for_the_lease_get_exactly_one_winner(self):
        wins, barrier = [], threading.Barrier(8)

        def go(i):
            barrier.wait()
            wins.append(self.store.acquire_lease("tick", f"h{i}", self.now[0], 600))
        ts = [threading.Thread(target=go, args=(i,)) for i in range(8)]
        [x.start() for x in ts]
        [x.join() for x in ts]
        self.assertEqual(sum(wins), 1)


class TestJobsAreIndependent(SchedBase):
    def test_a_crashing_refresh_does_not_stop_the_charge_job(self):
        self.install_location("locA")
        self.pending_scan("locA")
        self.transport.charge_ok = True
        self.installs.refresh_due_report = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("secret ACC-locA-1"))
        out = self.tick()
        self.assertEqual((out["errors"], out["retried"], out["charged"], out["last_error"]), (1, 1, 1, "RuntimeError"))
        self.assertNotIn("ACC-", json.dumps(scheduler.status(self.store)))

    def test_a_crashing_charge_job_does_not_stop_the_refresh_job(self):
        self.install_location("locA")
        self.now[0] += 86400 - 100
        orig = service.retry_charges
        service.retry_charges = lambda *a, **k: (_ for _ in ()).throw(ValueError("x"))
        try:
            out = self.tick()
        finally:
            service.retry_charges = orig
        self.assertEqual((out["errors"], out["renewed"], out["last_error"]), (1, 1, "ValueError"))
        self.assertTrue(self.tick()["ran"])


class TestRouteAndStatus(SchedBase):
    def call(self, method, path, secret=SECRET):
        return app.route(method, path, {}, {"X-Cron-Secret": secret} if secret is not None else {}, b"", None)

    def test_the_secret_is_required(self):
        os.environ.pop("AUDIT_CRON_SECRET")
        self.assertEqual(self.call("POST", "/cron/tick")[0], 503)
        self.assertEqual(self.call("GET", "/cron/status")[0], 503)
        os.environ["AUDIT_CRON_SECRET"] = SECRET
        for bad in (None, "", "wrong", SECRET + "x"):
            for m, p in (("POST", "/cron/tick"), ("GET", "/cron/status")):
                status, body = self.call(m, p, bad)
                self.assertEqual((status, body["error"]["code"]), (401, "unauthorized"))
                self.assertNotIn(SECRET, json.dumps(body))
        self.assertEqual(app.route("GET", "/cron/tick", {}, {"X-Cron-Secret": SECRET}, b"", None)[0], 404)

    def test_tick_and_status_over_http_shape_carry_no_secret_or_token(self):
        os.environ["AUDIT_ALERT_WEBHOOK_URL"] = "https://alerts.example/hook"
        self.assertEqual(self.call("GET", "/cron/status"), (200, {"last_run": None}))
        self.install_location("locA")
        self.install_location("locB")
        self.hl.refresh_status = 400
        self.now[0] += 86400 - 100
        status, out = self.call("POST", "/cron/tick")
        self.assertEqual((status, out["ran"]), (200, True))
        status, st_json = self.call("GET", "/cron/status")
        self.assertEqual(status, 200)
        self.assertEqual({k: st_json[k] for k in ("renewed", "failed", "retried", "charged", "errors", "last_error")},
                         {"renewed": 0, "failed": 2, "retried": 0, "charged": 0, "errors": 0, "last_error": None})
        self.assertTrue(st_json["last_run"])
        dump = json.dumps([out, st_json])
        rows = json.dumps([dict(r) for r in self.store.db.execute("SELECT access_enc, refresh_enc FROM installs")])
        secrets_ = [SECRET, CLIENT_SECRET, TOKEN_KEY, SETUP_SECRET, "ACC-", "REF-", "LEAKY"]
        secrets_ += [v for r in self.store.db.execute("SELECT access_enc, refresh_enc FROM installs") for v in r if v]
        for s in secrets_:
            self.assertNotIn(s, dump)
        self.assertNotIn(SECRET, "\n".join(self.catcher.lines))
        self.assertIn("access_enc", rows)

    def test_the_scheduler_never_calls_an_ai_engine(self):
        import inspect
        src = inspect.getsource(scheduler)
        self.assertNotIn("make_scanner", src)
        self.assertNotIn("run_scan", src)


if __name__ == "__main__":
    import unittest
    unittest.main()


class TestDeployScript(unittest.TestCase):
    """deploy/scheduler/tick.py against a throwaway loopback server: posts the header, never prints the secret."""
    def test_tick_script(self):
        import http.server, importlib.util, io, contextlib
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "deploy", "scheduler", "tick.py")
        spec = importlib.util.spec_from_file_location("audit_tick", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        seen = []

        class H(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                seen.append((self.path, self.headers.get("X-Cron-Secret")))
                raw = json.dumps({"ran": True, "renewed": 1, "failed": 0, "retried": 2, "charged": 1, "errors": 0}).encode()
                self.send_response(200); self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)

            def log_message(self, *a):
                pass
        srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        envf = os.path.join(tempfile.mkdtemp(), "env")
        with open(envf, "w") as f:
            f.write(f"AUDIT_CRON_SECRET='{SECRET}'\nPORT={srv.server_port}\n")
        saved = {k: os.environ.pop(k, None) for k in ("AUDIT_CRON_SECRET", "AUDIT_TICK_URL", "PORT")}
        os.environ.update({"AUDIT_ENV_FILE": envf, "AUDIT_TICK_LOCK": os.path.join(os.path.dirname(envf), "lock")})
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(mod.main(), 0)
            self.assertEqual(seen, [("/cron/tick", SECRET)])
            self.assertIn("result=ok", out.getvalue())
            self.assertNotIn(SECRET, out.getvalue())
            os.environ["AUDIT_TICK_URL"] = "http://example.com/cron/tick"           # a non-loopback URL is refused, nothing is sent
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(mod.main(), 1)
            self.assertIn("fail-config", out.getvalue())
            self.assertEqual(len(seen), 1)
        finally:
            srv.shutdown()
            srv.server_close()
            for k in ("AUDIT_ENV_FILE", "AUDIT_TICK_LOCK", "AUDIT_TICK_URL"):
                os.environ.pop(k, None)
            os.environ.update({k: v for k, v in saved.items() if v is not None})


class TestDuplicateUninstallThatWasReal(SchedBase):
    """Round 2, item 4: a byte-identical bare UNINSTALL after a reinstall is treated as a replay; if HighLevel really uninstalled,
    the next refresh is rejected, the location needs a reconnect, everything stops and one notice goes out."""
    def test_ignored_duplicate_then_a_rejected_refresh_ends_in_needs_reconnect_with_one_notice(self):
        os.environ["AUDIT_ALERT_WEBHOOK_URL"] = "https://alerts.example/hook"
        self.install_location("locA")
        un = {"type": "UNINSTALL", "locationId": "locA"}
        self.assertEqual(self.hook(un), (200, {"ok": True}))
        self.install_location("locA")                                              # the real reinstall
        self.assertEqual(self.hook(un), (200, {"ok": True, "duplicate": True}))   # treated as a replay: ignored
        self.assertEqual(self.installs.status("locA"), "connected")
        self.hl.refresh_status = 400                                               # HighLevel really did uninstall: refresh is rejected
        self.now[0] += 86400 - 400
        outs = []
        for _ in range(4):
            self.now[0] += TICK
            outs.append(self.tick())
        self.assertEqual(self.installs.status("locA"), "needs_reconnect")
        self.assertEqual(outs[0]["failed"], 1)
        self.assertEqual(self.scan("locA", 3)[0], 503)                             # scans stop
        n = len(self.transport.charges())
        self.transport.charge_ok = True
        self.now[0] += 3600
        self.tick()
        self.assertEqual(len(self.transport.charges()), n)                          # charges stop
        self.assertEqual([p for _u, p in self.notices], [{"event": "needs_reconnect", "location_id": "locA"}])   # one notice
