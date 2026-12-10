"""Part 2: switches and secrets around the live scanner. Offline: fake opener, NoNetwork guard."""
import json, os, tempfile, unittest
from unittest import mock

import app, config, scan, service, store as st, texts
from livescan import LiveScanner
from tests.base import Base, NoNetwork
from tests.test_livescan import KEY_A, KEY_B, FakeOpener, LiveBase, gem, cla, numbered

SENTINEL = "UNIQUE-MODEL-SENTENCE-12345"


def health():
    return app.route("GET", "/health", {}, {}, b"", None)[1]


class TestLiveFlags(LiveBase):
    def via_routes(self, opener):
        """Route scans through the real make_scanner with the fake opener injected."""
        real = scan.make_scanner
        return mock.patch.object(scan, "make_scanner", lambda: real(opener=opener))

    def test_p2_no_key_fails_closed(self):
        for k in ("AUDIT_GEMINI_API_KEY", "AUDIT_ANTHROPIC_API_KEY"):
            os.environ.pop(k)
        with self.assertRaises(scan.ScanError) as cm:
            scan.make_scanner()
        self.assertEqual(str(cm.exception), "live_ai_not_configured")
        self.assertEqual(self.post_form()[0], 502)
        self.assertEqual(self.store.spend_micro(st.month_of(st.now())), 0)
        self.assertEqual(self.crm.names("charge"), [])
        self.assertFalse(health()["ai_ready"])

    def test_p2_keys_not_leaked(self):
        op = FakeOpener()
        with self.via_routes(op):
            status, page = self.post_form()
            self.assertEqual(status, 200)
            sid = self.store.db.execute("SELECT id, report_token FROM scans").fetchone()
            report = app.route("GET", f"/r/{sid[0]}", {"k": [sid[1]]}, {}, b"", None)[1].body.decode()

            def boom(req, timeout=None):
                raise RuntimeError(f"connection failed for {KEY_A} and {KEY_B}")
            with self.via_routes(boom):
                status2, page2 = self.post_form(email="two@example.com")
        self.assertEqual(status2, 502)
        seen = [page.body.decode(), report, page2.body.decode(), repr(self.crm.calls), json.dumps(health()), "\n".join(self.store.db.iterdump())]
        for s in (KEY_A, KEY_B):
            for text in seen:
                self.assertNotIn(s, text)
        import llm
        for client in (llm.GeminiMemory(KEY_A, "", llm.Meter(1), boom), llm.ClaudeSearch(KEY_B, "", llm.Meter(1), boom)):
            with self.assertRaises(llm.EngineError) as cm:
                client.ask("q")
            self.assertNotIn(KEY_A + KEY_B, str(cm.exception))
            self.assertNotIn("test-key", str(cm.exception))
            self.assertIsNone(cm.exception.__cause__)
        sc = LiveScanner(config.get(), opener=boom)
        with self.assertRaises(scan.NoAnswer) as cm:
            sc.answer("q?", "x")
        self.assertNotIn("test-key", str(cm.exception))

    def test_p2_off_means_off(self):
        for k in ("AUDIT_LIVE_AI", "AUDIT_GEMINI_API_KEY", "AUDIT_ANTHROPIC_API_KEY"):
            os.environ.pop(k)
        self.assertIsInstance(scan.make_scanner(), scan.StoredScanner)
        status, page = self.post_form()
        self.assertEqual(status, 200)
        html = page.body.decode()
        self.assertIn("Score: 100 out of 100", html)                      # Bright Smile Dental is in the dentist fixture
        self.assertNotIn(texts.SOURCE_NOTE, html)
        self.assertEqual(self.action()[0], 200)
        self.assertFalse(health()["ai_ready"])
        self.assertEqual(self.store.spend_micro(st.month_of(st.now())), 0)

    def test_p2_pause_stops_live_scanner(self):
        op = FakeOpener()
        os.environ["AUDIT_AI_PAUSE"] = "1"
        with self.via_routes(op):
            self.assertEqual(self.post_form()[0], 503)
            self.assertEqual(self.action()[0], 503)
        self.assertEqual(op.requests, [])
        os.environ.pop("AUDIT_AI_PAUSE")
        with tempfile.TemporaryDirectory() as d:
            kill = os.path.join(d, "ai.kill")
            open(kill, "w").close()
            os.environ["AUDIT_AI_KILL_FILE"] = kill
            with self.via_routes(op):
                self.assertEqual(self.post_form()[0], 503)
        self.assertEqual(op.requests, [])
        self.assertEqual(self.crm.names("get_contact"), [])

    def test_p2_live_end_to_end_billing(self):
        op = FakeOpener()
        sc = LiveScanner(config.get(), opener=op)
        out = self.scan_once(sc)
        self.assertTrue(out["ok"])
        charges = self.crm.names("charge")
        self.assertEqual(len(charges), 1)
        self.assertEqual(charges[0][1]["eventId"], out["scan_id"])
        self.assertEqual(len(self.crm.names("event")), 1)
        row = self.store.scan(out["scan_id"])
        self.assertEqual(row["charge_status"], "posted")
        self.assertEqual(row["cost_micro"], round(sc.cost_usd * 1e6))
        self.assertEqual(row["cost_micro"], 166_600)                                    # 2 questions x (0.0183 + 0.065)
        bad = self.scan_once(LiveScanner(config.get(), opener=FakeOpener(RuntimeError("x"), TimeoutError())), 2)
        self.assertFalse(bad["ok"])
        self.assertEqual((len(self.crm.names("charge")), len(self.crm.names("event"))), (1, 1))

    def test_p2_source_note_only_when_live(self):
        for w in ("highlevel", "ghl", "sub-account", "agency", "location", "guarantee", "rank"):
            self.assertNotIn(w, texts.SOURCE_NOTE.lower())
        out = self.scan_once(LiveScanner(config.get(), opener=FakeOpener()))
        self.assertTrue(out["ok"])
        row = self.store.scan(out["scan_id"])
        report = app.route("GET", f"/r/{out['scan_id']}", {"k": [row["report_token"]]}, {}, b"", None)[1].body.decode()
        self.assertIn(texts.SOURCE_NOTE, report)
        self.assertIn(texts.SOURCE_NOTE, self.crm.names("note")[0][2])
        self.assertIn(texts.SOURCE_NOTE, self.crm.names("webhook")[0][2]["note"])
        os.environ.pop("AUDIT_LIVE_AI")
        out = self.scan_once(scan.StoredScanner(), 2)
        row = self.store.scan(out["scan_id"])
        report = app.route("GET", f"/r/{out['scan_id']}", {"k": [row["report_token"]]}, {}, b"", None)[1].body.decode()
        self.assertNotIn(texts.SOURCE_NOTE, report)
        self.assertNotIn(texts.SOURCE_NOTE, self.crm.names("note")[1][2])
        self.assertNotIn(texts.SOURCE_NOTE, self.crm.names("webhook")[1][2]["note"])

    def test_p2_no_model_text_stored(self):
        free = (f"1. **Alpha Co** - {SENTINEL}\n2. Beta Co\n3. Gamma Co\n4. Delta Co\n5. Epsilon Co\n{SENTINEL} is a free sentence.\n"
                f"Some long explanation {SENTINEL}")
        op = FakeOpener(gem(free), cla(free))
        out = self.scan_once(LiveScanner(config.get(), opener=op), business="Not Listed Inc", email="lead@example.com")
        self.assertTrue(out["ok"])
        self.assertTrue(all(len(p["others"]) <= 3 for p in out["per_question"]))
        row = self.store.scan(out["scan_id"])
        report = app.route("GET", f"/r/{out['scan_id']}", {"k": [row["report_token"]]}, {}, b"", None)[1].body.decode()
        dump = "\n".join(self.store.db.iterdump())
        for text in (dump, report, repr(self.crm.calls), json.dumps(row)):
            self.assertNotIn(SENTINEL, text)
        self.assertNotIn("lead@example.com", dump)
        self.assertEqual(json.loads(row["result"])["per"][0]["others"], ["Alpha Co", "Beta Co", "Gamma Co"])


class TestLeftovers(NoNetwork, Base):
    def test_p1_leftover_kill_file_is_absolute(self):
        os.environ["AUDIT_DB"] = os.path.join("some", "dir", "a.db")
        self.assertEqual(config.get()["KILL_FILE"], os.path.abspath(os.path.join("some", "dir", "ai.kill")))

    def test_p1_leftover_pause_before_installer_checks(self):
        os.environ.update({"AUDIT_LIVE_AI": "1", "AUDIT_AI_PAUSE": "1"})
        self.assertEqual(self.action()[0], 503)             # an action for a connected-or-not installer: no get_contact, no row
        self.assertEqual(self.crm.names("get_contact"), [])
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM scans").fetchone()[0], 0)
        self.assertEqual(service.run_scan(self.store, self.crm, "nobody", "form", {})["status"], 404)     # an unknown form still answers 404 first


class TestNoNetworkGuard(NoNetwork, Base):
    def test_p2_guard_active(self):
        import urllib.request
        with self.assertRaises(AssertionError):
            urllib.request.urlopen("https://example.invalid")

    def test_p2_ambient_keys_are_ignored_by_tests(self):
        from tests import base
        for k in ("GEMINI_API_KEY", "ANTHROPIC_API_KEY", "AUDIT_MODEL_GEMINI", "AUDIT_MODEL_CLAUDE"):
            self.assertIn(k, base.ENV)
        os.environ["GEMINI_API_KEY"], os.environ["ANTHROPIC_API_KEY"] = "zz-fake", "zz-fake"
        fresh = Base()
        fresh.setUp()
        try:
            self.assertEqual(config.get()["GEMINI_KEY"], "")
        finally:
            fresh.tearDown()


if __name__ == "__main__":
    unittest.main()
