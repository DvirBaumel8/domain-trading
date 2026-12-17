"""Part 1: kill switch and /health flags. Offline (NoNetwork)."""
import json, os, tempfile, urllib.request

import app, config, service
from tests.base import Base, NoNetwork


class CountingScanner:
    cost_usd = 0.0

    def __init__(self):
        self.calls = 0

    def answer(self, question, category):
        self.calls += 1
        return ["Bright Smile Dental"]


def health():
    status, body = app.route("GET", "/health", {}, {}, b"", None)
    assert status == 200
    return body


class TestSwitches(NoNetwork, Base):
    def scan_once(self, sc, i=1):
        return service.run_scan(self.store, self.crm, "inst1", "form", {"business": "Bright Smile Dental", "email": f"s{i}@x.co", "category": "dentist"},
                                ip=f"5.5.5.{i}", scanner=sc)

    def test_p1_network_guard_is_active(self):
        with self.assertRaises(AssertionError):
            urllib.request.urlopen("http://127.0.0.1:1/")

    def test_p1_pause_env_refuses_before_any_work(self):
        os.environ.update({"AUDIT_LIVE_AI": "1", "AUDIT_AI_PAUSE": "1"})
        sc = CountingScanner()
        out = self.scan_once(sc)
        self.assertEqual((out["ok"], out["code"], out["status"]), (False, "paused", 503))
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM scans").fetchone()[0], 0)
        self.assertEqual(sc.calls, 0)
        self.assertEqual([c for c in self.crm.calls if c[0] != "installed"], [])
        self.assertEqual(self.post_form()[0], 503)

    def test_p1_kill_file_pauses_without_restart(self):
        with tempfile.TemporaryDirectory() as d:
            kill = os.path.join(d, "ai.kill")
            os.environ.update({"AUDIT_LIVE_AI": "1", "AUDIT_AI_KILL_FILE": kill})
            self.assertTrue(self.scan_once(CountingScanner(), 1)["ok"])
            open(kill, "w").close()
            self.assertEqual(self.scan_once(CountingScanner(), 2)["code"], "paused")
            self.assertTrue(health()["ai_paused"])
            os.remove(kill)
            self.assertTrue(self.scan_once(CountingScanner(), 3)["ok"])
            self.assertFalse(health()["ai_paused"])

    def test_p1_pause_ignored_when_ai_off(self):
        with tempfile.TemporaryDirectory() as d:
            kill = os.path.join(d, "ai.kill")
            open(kill, "w").close()
            os.environ.update({"AUDIT_AI_PAUSE": "1", "AUDIT_AI_KILL_FILE": kill})
            self.assertEqual(self.post_form()[0], 200)

    def test_p1_default_kill_file_next_to_db(self):
        with tempfile.TemporaryDirectory() as d:
            os.environ["AUDIT_DB"] = os.path.join(d, "a.db")
            self.assertEqual(config.get()["KILL_FILE"], os.path.join(d, "ai.kill"))
        os.environ["AUDIT_DB"] = ":memory:"
        self.assertEqual(config.get()["KILL_FILE"], "")
        os.environ.update({"AUDIT_LIVE_AI": "1", "AUDIT_AI_KILL_FILE": ""})
        self.assertFalse(service._paused(config.get()))

    def test_p1_health_flags_default_off(self):
        os.environ.pop("AUDIT_LIVE_BILLING")
        h = health()
        for k, v in {"live_ai": False, "live_billing": False, "ai_paused": False, "ai_ready": False, "warnings": []}.items():
            self.assertEqual(h[k], v, k)

    def test_public_health_shows_no_cost_or_spend_figure(self):
        # CR-surface-bug-hunt-fixes item 6: internal cost and spend numbers are not public (the cap is still enforced)
        h = health()
        self.assertTrue(h["ok"])
        self.assertEqual([k for k in h if "cost" in k or "spend" in k], [])

    def test_p1_health_has_no_secret(self):
        os.environ.update({"AUDIT_GEMINI_API_KEY": "test-key-not-real-1", "AUDIT_FORM_SECRET": "test-secret-not-real-2",
                           "AUDIT_TOKEN_KEY": "test-secret-not-real-3"})
        dump = json.dumps(health())
        for s in ("test-key-not-real-1", "test-secret-not-real-2", "test-secret-not-real-3"):
            self.assertNotIn(s, dump)

    def test_p1_health_warns_billing_on_ai_off(self):
        os.environ["AUDIT_LIVE_BILLING"] = "1"
        self.assertEqual(health()["warnings"], ["billing_on_ai_off"])
        os.environ["AUDIT_LIVE_AI"] = "1"
        self.assertEqual(health()["warnings"], [])

    def test_p1_billing_off_posts_nothing(self):
        os.environ.pop("AUDIT_LIVE_BILLING")
        out = self.scan_once(CountingScanner())
        self.assertTrue(out["ok"])
        self.assertEqual(self.store.scan(out["scan_id"])["charge_status"], "disabled")
        self.assertEqual(self.crm.names("charge"), [])
