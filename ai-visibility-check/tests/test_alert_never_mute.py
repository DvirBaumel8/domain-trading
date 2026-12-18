"""CR-avc-redesign-analytics-v1 M18 (Acceptance 13): the never-mute list of real-error alerts. Each listed kind still
alerts; 404s and crawler bursts raise no alert. Offline: a temp local store, fake alert channels, made-up tokens."""
import glob, os, shutil, tempfile, unittest
from unittest import mock
import track_base as tb
import funnel, opslog, server, store_sqlite, track
from test_accuracy_intake import http as mem_http

HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.path.join(os.path.dirname(HERE), "engine", "aivis")
FAKE_TOKEN = "fake-alert-token-not-real"


class NeverMute(unittest.TestCase):
    def setUp(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("AVC_", "AIVIS_", "ORDERS_", "ALERT_"))}
        env.update({"ORDERS_REPO": "example/orders", "ALERT_GITHUB_TOKEN": FAKE_TOKEN,       # alerts on, store local
                    "ORDER_ALERT_WEBHOOK_URL": "http://alert.invalid/x"})
        p = mock.patch.dict(os.environ, env, clear=True); p.start(); self.addCleanup(p.stop)
        self.tmp = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.tmp, True)
        for name, value in (("LOCAL_ORDERS", os.path.join(self.tmp, "orders")),
                            ("send_github_issue", lambda t, b: self.issues.append((t, b)) or True),
                            ("http_call", lambda req, timeout=15: self.posts.append(req.data) or (200, b"ok"))):
            p = mock.patch.object(server, name, value); p.start(); self.addCleanup(p.stop)
        self.issues, self.posts = [], []

    def test_the_list_names_real_alert_kinds_only(self):
        self.assertTrue(set(server.NEVER_MUTE_EVENTS) <= set(server.ALERT_TITLES))
        for kind in ("new", "reservation", "refunded"):       # business notices, not errors: not on the list
            self.assertNotIn(kind, server.NEVER_MUTE_EVENTS)

    def test_each_listed_event_kind_still_alerts(self):
        for i, kind in enumerate(server.NEVER_MUTE_EVENTS):
            self.assertTrue(server.notify_event(kind, ref=f"pol_{i:04d}", ptype="base", webhook=True), kind)
            title, body = self.issues[-1]
            self.assertIn(server.ALERT_TITLES[kind], title, kind)
            self.assertEqual(len(self.posts), i + 1, kind)
        self.assertEqual(len(self.issues), len(server.NEVER_MUTE_EVENTS))

    def test_free_cap_alerts_through_the_real_helper(self):
        server.free_cap_alert("gemini", "2026-12", 9.5, 10.0)
        self.assertEqual([t for t, _ in self.issues], ["[AVC] free check monthly cap reached (gemini)"])

    def test_stale_backup_alerts(self):
        class Sqlite:
            kind, path = "sqlite", os.path.join(self.tmp, "db.sqlite3")
        texts = []
        with mock.patch.object(server, "alert", texts.append), mock.patch.object(server, "_BACKUP_ALERT_AT", [0.0]), \
                mock.patch.object(store_sqlite, "backup_due", lambda *a: False), \
                mock.patch.object(store_sqlite, "last_backup_at", lambda *a: None):
            server.backup_step(Sqlite())
        self.assertEqual(len(texts), 1)
        self.assertTrue(texts[0].startswith(server.NEVER_MUTE_TEXTS[1]))

    def test_backup_failure_text_is_the_listed_one(self):
        src = open(os.path.join(os.path.dirname(HERE), "scripts", "backup_db.py"), encoding="utf-8").read()
        self.assertIn('alert("' + server.NEVER_MUTE_TEXTS[0], src)

    def test_each_listed_engine_event_is_an_opslog_alert(self):
        src = "".join(open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(ENGINE, "**", "*.py"), recursive=True))
        for ev in server.NEVER_MUTE_OPSLOG:
            self.assertIn(f'opslog.alert("{ev}"', src, ev)

    def test_gaps_are_named(self):
        self.assertEqual(server.ALERT_GAPS, ("webhook_401", "5xx_api_intake", "5xx_polar_webhook", "5xx_go", "5xx_report_page"))


class NoAlertOnNoise(unittest.TestCase):
    """404s, a crawler burst and bot /go/ hits, with every counting switch on: no alert of any kind."""

    def setUp(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("AVC_", "AIVIS_", "ORDERS_", "ALERT_"))}
        env.update({"AVC_TRACK": "1", "AVC_TRACK_INTERNAL": "1", "AVC_FUNNEL": "1", "AVC_ATTRIB": "1",
                    "AVC_TRACK_ORIGIN_KEY": "k" * 40, "ORDER_ALERT_WEBHOOK_URL": "http://alert.invalid/x"})
        p = mock.patch.dict(os.environ, env, clear=True); p.start(); self.addCleanup(p.stop)
        self.tmp = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.tmp, True)
        self.now = tb.T0
        self.calls = []
        for obj, name, value in ((track, "data_dir", lambda: self.tmp), (track, "clock", lambda: self.now),
                                 (server, "LOCAL_ORDERS", os.path.join(self.tmp, "orders")),
                                 (server, "alert", lambda *a, **k: self.calls.append(("alert", a))),
                                 (server, "notify_event", lambda *a, **k: self.calls.append(("event", a))),
                                 (opslog, "alert", lambda *a, **k: self.calls.append(("opslog", a))),
                                 (server, "http_call", lambda *a, **k: self.calls.append(("http", a)) or (200, b""))):
            p = mock.patch.object(obj, name, value); p.start(); self.addCleanup(p.stop)
        track.reset(); funnel.reset()
        self.addCleanup(track.reset); self.addCleanup(funnel.reset)

    def test_404s_and_a_crawler_burst_raise_no_alert(self):
        for i in range(30):
            self.assertEqual(mem_http("GET", f"/nope-{i}.html", headers={"User-Agent": tb.BROWSER})[0], 404)
            self.assertEqual(mem_http("GET", "/go/payLinkNope", headers={"User-Agent": tb.BROWSER})[0], 404)
        for i in range(23):                                     # 23 raw GETs in 9 seconds, one /go/ GET
            self.now = tb.T0 + i * 9 / 22
            path = "/go/payLinkCheck" if i == 11 else "/"
            self.assertEqual(mem_http("GET", path, headers={"User-Agent": tb.BROWSER, "X-Forwarded-For": "203.0.113.9"})[0], 200)
        for ua in ("Googlebot/2.1", "curl/8.0", "python-requests/2.32", ""):
            mem_http("GET", "/go/payLinkCheck", headers={"User-Agent": ua})
            mem_http("HEAD", "/go/payLinkCheck", headers={"User-Agent": ua})
        track.flush()
        self.assertEqual(self.calls, [])
        _, ex = funnel.merged(tb.DAY, tb.DAY)
        self.assertEqual(ex[(tb.DAY, "burst")], 1)               # the burst is counted as traffic, not alerted
