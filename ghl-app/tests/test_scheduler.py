"""deploy/scheduler: tick.py against a stub on 127.0.0.1, plus static checks of the units and INSTALL.md."""
import fcntl, json, os, socket, subprocess, sys, tempfile, threading, time, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SCHED = os.path.join(HERE, "..", "deploy", "scheduler")
TICK = os.path.join(SCHED, "tick.py")
SECRET = "sek-cron-TICK-9f3"
DISABLED = {"enabled": False, "started": [], "skipped_trial": [], "skipped_free": []}
ENABLED = {"enabled": True, "started": [{"location_id": "L1", "key": "2026-W49", "status": "done", "cost_usd": 0.03}],
           "skipped_trial": [], "skipped_free": ["L9"]}


class Stub:
    """Answers POST with (status, body bytes, delay); records path, method and X-Cron-Secret."""

    def __init__(self, status=200, body=DISABLED, delay=0.0, echo_secret=False):
        self.status, self.delay, self.echo = status, delay, echo_secret
        self.body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.seen = []
        stub = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                stub.seen.append((self.command, self.path, self.headers.get("X-Cron-Secret")))
                if stub.delay:
                    time.sleep(stub.delay)
                body = stub.body
                if stub.echo:
                    body = json.dumps({"error": {"code": "unauthorized", "message": "got " + str(self.headers.get("X-Cron-Secret")),
                                                 "details": {"headers": dict(self.headers)}}}).encode()
                try:
                    self.send_response(stub.status)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("X-Echo", str(self.headers.get("X-Cron-Secret")) if stub.echo else "-")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except OSError:
                    pass

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.srv.daemon_threads = True
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}/cron/tick"
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


def closed_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name
        self.envfile = os.path.join(self.dir, ".env")
        self.lock = os.path.join(self.dir, "lock")
        self.state = os.path.join(self.dir, "state.json")
        self.log = os.path.join(self.dir, "tick.log")
        self.write_env(f"# app env\n\nGHL_APP_ENABLED=0\nGHL_CRON_SECRET='{SECRET}'\n")
        self.stubs = []

    def tearDown(self):
        for s in self.stubs:
            s.close()
        self.tmp.cleanup()

    def write_env(self, text):
        with open(self.envfile, "w") as f:
            f.write(text)

    def stub(self, **kw):
        s = Stub(**kw)
        self.stubs.append(s)
        return s

    def run_tick(self, url, **extra):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GHL_") and k != "PORT"}
        env.update({"GHL_ENV_FILE": self.envfile, "GHL_TICK_URL": url, "GHL_TICK_LOCK": self.lock,
                    "GHL_TICK_STATE": self.state, "GHL_TICK_LOG_FILE": self.log})
        env.update(extra)
        t0 = time.monotonic()
        p = subprocess.run([sys.executable, TICK], env=env, capture_output=True, text=True, timeout=60)
        p.elapsed = time.monotonic() - t0
        return p

    def failures(self):
        with open(self.state) as f:
            return json.load(f)["failures"]

    def assert_no_secret(self, p):
        for name, text in (("stdout", p.stdout), ("stderr", p.stderr)):
            self.assertNotIn(SECRET, text, name)
        for path in (self.log, self.state, self.lock):
            if os.path.exists(path):
                with open(path, errors="replace") as f:
                    self.assertNotIn(SECRET, f.read(), path)


class TestResults(Case):
    def test_disabled_is_success(self):
        s = self.stub(body=DISABLED)
        p = self.run_tick(s.url)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("result=ok-disabled status=200", p.stderr)
        self.assertEqual(self.failures(), 0)
        self.assertEqual(s.seen, [("POST", "/cron/tick", SECRET)])
        self.assert_no_secret(p)

    def test_enabled_counts(self):
        s = self.stub(body=ENABLED)
        p = self.run_tick(s.url)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("result=ok status=200", p.stderr)
        self.assertIn('summary="enabled=true started=1 skipped_trial=0 skipped_free=1 L1:2026-W49:done:0.03"', p.stderr)
        with open(self.log) as f:
            self.assertIn("result=ok status=200", f.read())
        self.assert_no_secret(p)

    def test_auth_failures_alert_and_reset(self):
        s = self.stub(status=401, echo_secret=True)
        p = self.run_tick(s.url)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("result=fail-auth status=401", p.stderr)
        self.assertEqual(self.failures(), 1)
        self.assert_no_secret(p)
        self.assertEqual(self.run_tick(s.url).returncode, 1)
        p = self.run_tick(s.url)
        self.assertEqual(p.returncode, 2)
        self.assertIn("ALERT: 3 consecutive tick failures, last ok never", p.stderr)
        self.assertEqual(self.failures(), 3)
        self.assert_no_secret(p)
        ok = self.stub(body=DISABLED)
        p = self.run_tick(ok.url)
        self.assertEqual(p.returncode, 0)
        self.assertEqual(self.failures(), 0)
        s.status = 401
        p = self.run_tick(s.url)
        self.assertEqual(p.returncode, 1)
        self.assertNotIn("last ok never", p.stderr)

    def test_timeout(self):
        s = self.stub(delay=3)
        p = self.run_tick(s.url, GHL_TICK_TIMEOUT="1")
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("result=fail-timeout", p.stderr)
        self.assertLess(p.elapsed, 5)
        self.assert_no_secret(p)

    def test_connection_refused(self):
        p = self.run_tick(f"http://127.0.0.1:{closed_port()}/cron/tick")
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("result=fail-conn status=-", p.stderr)
        self.assert_no_secret(p)

    def test_http_500(self):
        s = self.stub(status=500, body={"error": {"code": "internal", "message": "boom", "details": {}}})
        p = self.run_tick(s.url)
        self.assertEqual(p.returncode, 1)
        self.assertIn('result=fail-http status=500', p.stderr)
        self.assertIn('summary="error=internal"', p.stderr)
        self.assertNotIn("boom", p.stderr)

    def test_non_json_body(self):
        s = self.stub(body=b"<html>hello " + SECRET.encode() + b"</html>")
        p = self.run_tick(s.url)
        self.assertEqual(p.returncode, 1)
        self.assertIn("result=fail-body status=200", p.stderr)
        self.assert_no_secret(p)

    def test_overlap_skips(self):
        s = self.stub()
        with open(self.lock, "w") as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            p = self.run_tick(s.url)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("result=skipped", p.stderr)
        self.assertIn("skipped: previous tick still running", p.stderr)
        self.assertEqual(s.seen, [])


class TestConfig(Case):
    def test_env_file_parsing(self):
        s = self.stub()
        self.write_env('# comment\n\n  # indented comment\nGHL_APP_ENABLED="0"\nexport OTHER=x\nGHL_CRON_SECRET="' + SECRET + '"\n')
        p = self.run_tick(s.url)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(s.seen[-1][2], SECRET)
        self.write_env("GHL_CRON_SECRET=" + SECRET + "\n")
        self.run_tick(s.url)
        self.assertEqual(s.seen[-1][2], SECRET)

    def test_process_env_wins(self):
        s = self.stub()
        p = self.run_tick(s.url, GHL_CRON_SECRET="from-env-77")
        self.assertEqual(p.returncode, 0)
        self.assertEqual(s.seen[-1][2], "from-env-77")

    def test_missing_secret(self):
        s = self.stub()
        self.write_env("GHL_APP_ENABLED=0\n")
        p = self.run_tick(s.url)
        self.assertEqual(p.returncode, 1)
        self.assertIn("result=fail-config", p.stderr)
        self.assertEqual(s.seen, [])

    def test_default_url_uses_port(self):
        s = self.stub()
        port = s.url.split(":")[2].split("/")[0]
        self.write_env(f"PORT={port}\nGHL_CRON_SECRET={SECRET}\n")
        env = {k: v for k, v in os.environ.items() if not k.startswith("GHL_") and k != "PORT"}
        env.update({"GHL_ENV_FILE": self.envfile, "GHL_TICK_LOCK": self.lock, "GHL_TICK_STATE": self.state})
        p = subprocess.run([sys.executable, TICK], env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(s.seen, [("POST", "/cron/tick", SECRET)])

    def test_remote_refused(self):
        for url in ("http://example.invalid/cron/tick", "https://127.0.0.1:1/cron/tick", "http://10.0.0.5:8080/cron/tick"):
            if os.path.exists(self.state):
                os.remove(self.state)
            p = self.run_tick(url)
            self.assertEqual(p.returncode, 1, url)
            self.assertIn("result=fail-config", p.stderr)
            self.assertIn("GHL_TICK_ALLOW_REMOTE", p.stderr)
            self.assert_no_secret(p)

    def test_remote_allowed_with_flag(self):
        s = self.stub()
        self.assertEqual(self.run_tick(s.url.replace("127.0.0.1", "localhost")).returncode, 0)
        other = s.url.replace("127.0.0.1", "0.0.0.0")      # not loopback by name; on Linux it reaches this host
        p = self.run_tick(other)
        self.assertEqual(p.returncode, 1)
        self.assertIn("result=fail-config", p.stderr)
        self.assertEqual(len(s.seen), 1)
        p = self.run_tick(other, GHL_TICK_ALLOW_REMOTE="1")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(len(s.seen), 2)
        self.assert_no_secret(p)

    def test_alert_hook(self):
        out = os.path.join(self.dir, "alerts.txt")
        hook = os.path.join(self.dir, "hook.py")
        with open(hook, "w") as f:
            f.write("import os, sys\nwith open(sys.argv[1], 'a') as f:\n"
                    "    f.write(sys.argv[-1] + ' | env:' + str('GHL_CRON_SECRET' in os.environ) + '\\n')\n")
        cmd = f"{sys.executable} {hook} {out}"
        bad = self.stub(status=401, echo_secret=True)
        for _ in range(4):
            self.run_tick(bad.url, GHL_TICK_ALERT_CMD=cmd, GHL_CRON_SECRET=SECRET)
        ok = self.stub()
        self.run_tick(ok.url, GHL_TICK_ALERT_CMD=cmd, GHL_CRON_SECRET=SECRET)
        self.run_tick(ok.url, GHL_TICK_ALERT_CMD=cmd, GHL_CRON_SECRET=SECRET)
        with open(out) as f:
            lines = f.read().splitlines()
        self.assertEqual(len(lines), 2, lines)
        self.assertIn("ALERT: 3 consecutive tick failures", lines[0])
        self.assertIn("recovered after 4", lines[1])
        for line in lines:
            self.assertNotIn(SECRET, line)
            self.assertTrue(line.endswith("env:False"), line)


class TestFiles(unittest.TestCase):
    def read(self, name):
        with open(os.path.join(SCHED, name)) as f:
            return f.read()

    def test_units(self):
        svc, timer = self.read("ghl-tick.service"), self.read("ghl-tick.timer")
        for w in ("Type=oneshot", "TimeoutStartSec=960", "ExecStart=/usr/bin/python3 /opt/ghl/scheduler/tick.py",
                  "Environment=GHL_ENV_FILE=/opt/ghl/.env", "RuntimeDirectory=ghl-tick", "StateDirectory=ghl-tick",
                  "NoNewPrivileges=yes", "ProtectSystem=strict", "ReadOnlyPaths=/opt/ghl", "SyslogIdentifier=ghl-tick"):
            self.assertIn(w, svc)
        for w in ("OnBootSec=2min", "OnUnitActiveSec=5min", "AccuracySec=30s", "Persistent=true", "WantedBy=timers.target"):
            self.assertIn(w, timer)
        rot = self.read("ghl-tick.logrotate")
        for w in ("weekly", "rotate 8", "compress", "missingok", "notifempty", "copytruncate"):
            self.assertIn(w, rot)

    def test_no_secret_value_in_folder(self):
        for name in os.listdir(SCHED):
            path = os.path.join(SCHED, name)
            if os.path.isfile(path):
                with open(path, errors="replace") as f:
                    self.assertNotIn("GHL_CRON_SECRET=", f.read(), name)

    def test_install_doc(self):
        t = self.read("INSTALL.md")
        for w in ("systemctl enable --now ghl-tick.timer", "journalctl -u ghl-tick.service", "ok-disabled",
                  "systemctl disable --now ghl-tick.timer", "test -r", "mode 600", "GHL_APP_ENABLED=1"):
            self.assertIn(w, t)


if __name__ == "__main__":
    unittest.main()
