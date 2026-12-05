"""Webhook replay (issue 268, C3): freshness window, body-hash dedupe for payloads without a webhookId, bare INSTALL replays,
reconnect via OAuth, retry after a failure. Signed with the test key; nothing touches the network."""
import datetime

from tests.test_install import InstallBase, app


def iso(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).isoformat()


class TestWebhookReplay(InstallBase):
    def setUp(self):
        super().setUp()
        self.now[0] = 1_800_000_000.0                           # a realistic epoch: millisecond values are told from seconds by size
    def counted(self, name):
        calls, orig = [], getattr(self.installs, name)
        setattr(self.installs, name, lambda *a, **k: (calls.append(a), orig(*a, **k))[1])
        return calls

    def test_same_body_twice_without_an_id_has_one_effect(self):
        self.install_location("locA")
        calls = self.counted("uninstall_location")
        body = {"type": "UNINSTALL", "locationId": "locA"}
        self.assertEqual(self.hook(body), (200, {"ok": True}))
        self.assertEqual(self.hook(body), (200, {"ok": True, "duplicate": True}))
        self.assertEqual(len(calls), 1)
        self.assertEqual(self.installs.status("locA"), "uninstalled")

    def test_stale_or_future_timestamp_is_refused_and_changes_nothing(self):
        self.install_location("locA")
        for ts in (iso(self.now[0] - 301), (self.now[0] - 301) * 1000, str(int(self.now[0] - 3600)), iso(self.now[0] + 61)):
            status, out = self.hook({"type": "UNINSTALL", "locationId": "locA", "timestamp": ts})
            self.assertEqual((status, out["error"]["code"]), (400, "stale_webhook"), ts)
            self.assertEqual(self.installs.status("locA"), "connected")
        # a refused event claims nothing: the same body can still be processed once it is fresh (retry with a new clock)
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM webhooks_seen").fetchone()[0], 0)

    def test_timestamp_inside_the_window_is_accepted_in_every_format(self):
        for i, ts in enumerate((iso(self.now[0] - 299), self.now[0] + 59, int((self.now[0] - 10) * 1000), str(int(self.now[0])))):
            loc = f"loc{i}"
            self.install_location(loc)
            self.assertEqual(self.hook({"type": "UNINSTALL", "locationId": loc, "timestamp": ts})[0], 200, ts)
            self.assertEqual(self.installs.status(loc), "uninstalled")

    def test_window_is_configurable_and_garbage_timestamps_are_ignored(self):
        import os
        os.environ["AUDIT_WEBHOOK_MAX_AGE"] = "30"
        self.install_location("locA")
        self.assertEqual(self.hook({"type": "UNINSTALL", "locationId": "locA", "timestamp": iso(self.now[0] - 40)})[0], 400)
        for junk in ("not a date", {"a": 1}, [1], True, -5, "", None):
            self.assertEqual(self.hook({"type": "UNINSTALL", "locationId": "locA", "timestamp": junk})[0], 200, junk)
            self.install_location("locA")                       # OAuth again

    def _uninstalled_company_location(self):
        self.hl.codes["cc"] = (200, self.hl.tokens("co1", userType="Company", companyId="co1", approvedLocations=["locA"]))
        self.assertEqual(app.route("GET", "/oauth/callback", {"code": ["cc"]}, {}, b"", None)[0], 200)
        self.assertEqual(self.hook({"type": "UNINSTALL", "locationId": "locA", "webhookId": "u1"})[0], 200)
        self.assertEqual(self.installs.status("locA"), "uninstalled")

    def test_bare_install_does_not_reconnect_an_uninstalled_location(self):
        self._uninstalled_company_location()
        self.assertEqual(self.hook({"type": "INSTALL", "locationId": "locA", "companyId": "co1"}), (200, {"ok": True, "ignored": True}))
        self.assertEqual(self.installs.status("locA"), "uninstalled")
        self.assertIsNone(self.store.get_install("locA")["access_enc"])
        self.assertEqual(self.scan("locA")[0], 503)
        self.assertEqual(self.hook({"type": "INSTALL", "locationId": "locA", "companyId": "co1", "timestamp": iso(self.now[0] - 1000)})[0], 400)
        self.assertEqual(self.installs.status("locA"), "uninstalled")

    def test_fresh_install_reconnects(self):
        self._uninstalled_company_location()
        self.assertEqual(self.hook({"type": "INSTALL", "locationId": "locA", "companyId": "co1", "timestamp": iso(self.now[0] - 5)}), (200, {"ok": True}))
        self.assertEqual(self.installs.status("locA"), "connected")

    def test_install_with_an_unseen_id_reconnects_and_a_replay_does_nothing(self):
        self._uninstalled_company_location()
        calls = self.counted("on_install")
        p = {"type": "INSTALL", "locationId": "locA", "companyId": "co1", "webhookId": "i1"}
        self.assertEqual(self.hook(p), (200, {"ok": True}))
        self.assertEqual(self.installs.status("locA"), "connected")
        self.assertEqual(self.hook(p), (200, {"ok": True, "duplicate": True}))
        self.assertEqual(len(calls), 1)

    def test_same_id_replay_is_a_no_op_even_after_a_reconnect(self):
        self.install_location("locA")
        p = {"type": "UNINSTALL", "locationId": "locA", "webhookId": "u9"}
        self.assertEqual(self.hook(p)[0], 200)
        self.install_location("locA")                           # OAuth reinstall: id-keyed claims are never forgotten
        self.assertEqual(self.hook(p), (200, {"ok": True, "duplicate": True}))
        self.assertEqual(self.installs.status("locA"), "connected")

    def test_identical_bare_uninstall_body_is_not_applied_to_a_later_install(self):
        self.install_location("locA")
        body = {"type": "UNINSTALL", "locationId": "locA"}
        self.assertEqual(self.hook(body), (200, {"ok": True}))
        self.assertEqual(self.hook(body), (200, {"ok": True, "duplicate": True}))
        self.install_location("locA")
        self.assertEqual(self.installs.status("locA"), "connected")
        self.assertEqual(self.hook(body), (200, {"ok": True, "duplicate": True}))      # C3b: a replay never ends a later install
        self.assertEqual(self.installs.status("locA"), "connected")

    def test_company_uninstall_body_is_not_applied_again_after_a_company_reinstall(self):
        def company_install():
            self.hl.codes["cc"] = (200, self.hl.tokens("co1", userType="Company", companyId="co1", approvedLocations=["locA"]))
            self.assertEqual(app.route("GET", "/oauth/callback", {"code": ["cc"]}, {}, b"", None)[0], 200)
        body = {"type": "UNINSTALL", "companyId": "co1"}
        company_install()
        self.assertEqual(self.hook(body), (200, {"ok": True}))
        company_install()
        self.assertEqual(self.hook(body), (200, {"ok": True, "duplicate": True}))
        self.assertEqual(self.installs.status("locA"), "connected")

    def test_a_failure_releases_the_claim_so_the_retry_runs(self):
        self.install_location("locA")
        orig, boom = self.installs.uninstall_location, [True]

        def flaky(loc):
            if boom.pop() if boom else False:
                raise RuntimeError("db down")
            return orig(loc)
        self.installs.uninstall_location = flaky
        for payload in ({"type": "UNINSTALL", "locationId": "locA"}, {"type": "UNINSTALL", "locationId": "locA", "webhookId": "r1"}):
            boom[:] = [True]
            self.assertEqual(self.hook(payload)[0], 500)
            self.assertEqual(self.installs.status("locA"), "connected")
            self.assertEqual(self.hook(payload), (200, {"ok": True}))
            self.assertEqual(self.installs.status("locA"), "uninstalled")
            self.install_location("locA")

    def test_uninstall_replay_on_an_uninstalled_location_stays_a_no_op(self):
        self.install_location("locA")
        self.hook({"type": "UNINSTALL", "locationId": "locA", "webhookId": "a"})
        before = self.raw_row("locA")
        self.assertEqual(self.hook({"type": "UNINSTALL", "locationId": "locA", "webhookId": "b"})[0], 200)
        self.assertEqual(self.raw_row("locA")["status"], before["status"])


class TestMigration(InstallBase):
    def test_an_old_database_is_upgraded_and_keeps_its_rows(self):
        import os, sqlite3, tempfile
        import store as st
        path = os.path.join(tempfile.mkdtemp(), "old.db")
        old = sqlite3.connect(path)
        old.executescript("""CREATE TABLE webhooks_seen(id TEXT PRIMARY KEY, at TEXT NOT NULL);
          CREATE TABLE installs(location_id TEXT PRIMARY KEY, company_id TEXT, user_type TEXT, access_enc TEXT, refresh_enc TEXT,
            expires_at REAL, status TEXT NOT NULL, scopes TEXT, updated TEXT NOT NULL);
          CREATE TABLE scans(id TEXT PRIMARY KEY, installer_id TEXT NOT NULL, source TEXT NOT NULL, ip_hash TEXT, visitor_hash TEXT,
            day TEXT NOT NULL, month TEXT NOT NULL, status TEXT NOT NULL, cost_micro INTEGER NOT NULL, score INTEGER, report_token TEXT,
            charge_status TEXT, event_fired INTEGER NOT NULL DEFAULT 0, result TEXT, created TEXT NOT NULL);
          INSERT INTO webhooks_seen VALUES('w1','t'); INSERT INTO installs VALUES('L','c','Location','a','r',1,'connected','s','t');""")
        old.commit(); old.close()
        s = st.Store(path)
        s2 = st.Store(path)                                     # a second open is a no-op
        cols = lambda t: [r[1] for r in s.db.execute(f"PRAGMA table_info({t})")]   # noqa: E731
        self.assertIn("location_id", cols("webhooks_seen"))
        self.assertIn("reconnect_notified", cols("installs"))
        self.assertTrue({"charge_tries", "charge_last_try"} <= set(cols("scans")))
        self.assertFalse(s.claim_webhook("w1"))
        self.assertEqual(s.get_install("L")["reconnect_notified"], 0)
        s.close(); s2.close()


if __name__ == "__main__":
    import unittest
    unittest.main()


class TestReplayAfterReinstall(InstallBase):
    def setUp(self):
        super().setUp()
        self.now[0] = 1_800_000_000.0

    def test_timestamp_without_id_is_a_duplicate_after_a_reinstall(self):
        self.install_location("locA")
        body = {"type": "UNINSTALL", "locationId": "locA", "timestamp": iso(self.now[0])}
        self.assertEqual(self.hook(body), (200, {"ok": True}))
        self.install_location("locA")
        self.assertEqual(self.hook(body), (200, {"ok": True, "duplicate": True}))
        self.assertEqual(self.installs.status("locA"), "connected")

    def test_install_without_id_cannot_be_replayed_to_reconnect(self):
        self.install_location("locA")
        self.hook({"type": "UNINSTALL", "locationId": "locA", "webhookId": "u1"})
        body = {"type": "INSTALL", "locationId": "locA", "timestamp": iso(self.now[0])}
        self.hook(body)
        self.hook({"type": "UNINSTALL", "locationId": "locA", "webhookId": "u2"})
        self.assertEqual(self.hook(body), (200, {"ok": True, "duplicate": True}))
        self.assertEqual(self.installs.status("locA"), "uninstalled")

    def test_bare_uninstall_never_disconnects_a_later_install(self):
        self.install_location("locA")
        body = {"type": "UNINSTALL", "locationId": "locA"}
        self.hook(body)
        self.install_location("locA")
        self.now[0] += 86400
        self.assertEqual(self.hook(body), (200, {"ok": True, "duplicate": True}))
        self.assertEqual(self.installs.status("locA"), "connected")


class TestNamedReplaySequences(InstallBase):
    """Round 2, item 3: the exact sequences of issue 270 (C3b), for UNINSTALL and INSTALL, location and company level."""
    def setUp(self):
        super().setUp()
        self.now[0] = 1_800_000_000.0

    def company_install(self):
        self.hl.codes["cc"] = (200, self.hl.tokens("co1", userType="Company", companyId="co1", approvedLocations=["locA"]))
        self.assertEqual(app.route("GET", "/oauth/callback", {"code": ["cc"]}, {}, b"", None)[0], 200)

    def ignored_or_duplicate(self, out):
        self.assertEqual(out[0], 200)
        self.assertTrue(out[1].get("duplicate") or out[1].get("ignored"), out)

    def test_location_connect_uninstall_reinstall_replay_uninstall(self):
        self.install_location("locA")
        un = {"type": "UNINSTALL", "locationId": "locA"}                       # no webhookId, no timestamp
        self.assertEqual(self.hook(un), (200, {"ok": True}))
        self.assertEqual(self.installs.status("locA"), "uninstalled")
        self.install_location("locA")
        self.assertEqual(self.installs.status("locA"), "connected")
        self.assertEqual(self.hook(un), (200, {"ok": True, "duplicate": True}))
        self.assertEqual(self.installs.status("locA"), "connected")

    def test_location_bare_install_is_ignored_then_replays_after_reinstall_change_nothing(self):
        self.install_location("locA")
        un, inst = {"type": "UNINSTALL", "locationId": "locA"}, {"type": "INSTALL", "locationId": "locA"}
        self.assertEqual(self.hook(un), (200, {"ok": True}))
        self.assertEqual(self.hook(inst), (200, {"ok": True, "ignored": True}))   # the location is uninstalled
        self.assertEqual(self.installs.status("locA"), "uninstalled")
        self.install_location("locA")
        self.assertEqual(self.installs.status("locA"), "connected")
        for body in (inst, un):
            self.ignored_or_duplicate(self.hook(body))
            self.assertEqual(self.installs.status("locA"), "connected", body["type"])

    def test_company_connect_uninstall_reinstall_replay_uninstall(self):
        self.company_install()
        un = {"type": "UNINSTALL", "companyId": "co1"}
        self.assertEqual(self.hook(un), (200, {"ok": True}))
        self.assertEqual(self.installs.status("locA"), "uninstalled")
        self.company_install()
        self.assertEqual(self.installs.status("locA"), "connected")
        self.assertEqual(self.hook(un), (200, {"ok": True, "duplicate": True}))
        self.assertEqual(self.installs.status("locA"), "connected")

    def test_company_bare_install_and_uninstall_replays_after_reinstall(self):
        self.company_install()
        un, inst = {"type": "UNINSTALL", "companyId": "co1"}, {"type": "INSTALL", "companyId": "co1"}
        self.assertEqual(self.hook(un), (200, {"ok": True}))
        self.ignored_or_duplicate(self.hook(inst))                             # delivered while uninstalled: nothing reconnects
        self.assertEqual(self.installs.status("locA"), "uninstalled")
        self.company_install()
        self.assertEqual(self.installs.status("locA"), "connected")
        for body in (inst, un):
            self.ignored_or_duplicate(self.hook(body))
            self.assertEqual(self.installs.status("locA"), "connected", body["type"])
