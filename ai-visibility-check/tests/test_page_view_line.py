"""PV stdout line (3 Dec 2026): one grep-friendly line per successful public HTML GET. No network."""
import os, queue, re, sys, unittest, unittest.mock, urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "site"))
import server_base
import refs, server

PV = re.compile(r"^PV \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ (/[A-Za-z0-9/._~%-]*) ref=([a-z0-9-]+)$")


class PureLine(unittest.TestCase):
    """refs.pv_line / refs.pv_ref: no server, no threads, no stdout."""

    def line(self, target):
        return refs.pv_line(target)

    def one(self, target, path, ref):
        line = self.line(target)
        m = PV.match(line)
        self.assertTrue(m, line)
        self.assertEqual((m.group(1), m.group(2)), (path, ref))
        self.assertNotIn("\n", line)
        self.assertNotIn("\r", line)

    def test_new_ref(self):
        self.one("/?ref=e01", "/", "e01")
        self.one("/agency.html?ref=E99", "/agency.html", "e99")

    def test_existing_ref(self):
        self.one("/?ref=email-agency", "/", "email-agency")
        self.one("/?ref=Dir-Taaft", "/", "dir-taaft")

    def test_disallowed_ref(self):
        for r in ("not-a-ref", "e00", "e1", "e100", ""):
            self.one(f"/?ref={r}", "/", "-")

    def test_no_ref(self):
        self.one("/", "/", "-")

    def test_injection(self):
        for r in ("e01%0Ainjected", "e01%0A", "e01%0D%0APV%20x", "e01%20x", "%0Ae01"):
            self.one(f"/?ref={r}", "/", "-")
            self.assertNotIn("injected", self.line(f"/?ref={r}"))
        self.one("/?ref=e01%0Aok", "/", "-")

    def test_unsafe_path_prints_nothing(self):
        self.assertEqual(self.line("/a\nPV x"), "")
        self.assertEqual(self.line("/a b"), "")

    def test_no_ip_or_user_agent(self):
        # the line is built from the request target only: it has no way to carry headers or the peer address
        line = self.line("/?ref=e01")
        for bad in ("SecretAgent", "127.0.0.1", "203.0.113.7"):
            self.assertNotIn(bad, line)


class PageViewRequest(server_base.ServerCase):
    """Request level, deterministic: the handler thread prints after writing the body, so wait for the
    handler's own `finish()` (always the last step of a request) instead of racing the client."""

    def setUp(self):
        self.printed, self.done = [], queue.Queue()
        orig_finish = server.H.finish

        def finish(h):
            try:
                orig_finish(h)
            finally:
                self.done.put(1)

        for p in (unittest.mock.patch.object(server, "print", lambda *a, **k: self.printed.append(" ".join(map(str, a))),
                                             create=True),
                  unittest.mock.patch.object(server.H, "finish", finish)):
            p.start(); self.addCleanup(p.stop)

    def get(self, target, headers=None):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{target}", headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                code = r.status; r.read()
        except urllib.error.HTTPError as e:
            code = e.code
        self.done.get(timeout=10)
        return code

    def test_logs_one_line(self):
        self.assertEqual(self.get("/?ref=e01", {"User-Agent": "SecretAgent/9.9", "X-Forwarded-For": "203.0.113.7"}), 200)
        self.assertEqual(len(self.printed), 1, self.printed)
        m = PV.match(self.printed[0])
        self.assertTrue(m, self.printed)
        self.assertEqual((m.group(1), m.group(2)), ("/", "e01"))
        for bad in ("SecretAgent", "127.0.0.1", "203.0.113.7"):
            self.assertNotIn(bad, self.printed[0])

    def test_injection_and_disallowed(self):
        for r, want in (("e01%0Ainjected", "-"), ("not-a-ref", "-"), ("E99", "e99")):
            self.printed.clear()
            self.assertEqual(self.get(f"/?ref={r}"), 200)
            self.assertEqual(len(self.printed), 1, self.printed)
            self.assertTrue(self.printed[0].endswith(f" ref={want}"), self.printed)
            self.assertNotIn("injected", self.printed[0])

    def test_non_pages_log_nothing(self):
        for t in ("/health", "/healthz", "/robots.txt", "/sitemap.xml", "/llms.txt", "/assets/style.css",
                  "/assets/app.js", "/favicon.ico", "/nope.html"):
            self.get(t + "?ref=e01")
            self.assertEqual(self.printed, [], t)


if __name__ == "__main__":
    unittest.main()
