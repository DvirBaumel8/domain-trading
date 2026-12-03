"""PV stdout line (3 Dec 2026): one grep-friendly line per successful public HTML GET. No network."""
import contextlib, io, os, re, sys, unittest, urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "site"))
import server_base

PV = re.compile(r"^PV \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ (/[A-Za-z0-9/._~%-]*) ref=([a-z0-9-]+)$")


class PageViewLine(server_base.ServerCase):
    def get(self, target, headers=None):
        """(status, captured stdout). The handler runs in a server thread; redirect_stdout is process-wide."""
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            req = urllib.request.Request(f"http://127.0.0.1:{self.port}{target}", headers=headers or {})
            try:
                with urllib.request.urlopen(req, timeout=10) as r:
                    code = r.status; r.read()
            except urllib.error.HTTPError as e:
                code = e.code
        return code, buf.getvalue()

    def one(self, target, path, ref, headers=None):
        code, out = self.get(target, headers)
        self.assertEqual(code, 200)
        self.assertEqual(out.count("PV "), 1, out)
        lines = out.splitlines()
        self.assertEqual(len(lines), 1, out)
        m = PV.match(lines[0])
        self.assertTrue(m, lines[0])
        self.assertEqual((m.group(1), m.group(2)), (path, ref))
        return out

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
            out = self.one(f"/?ref={r}", "/", "-")
            self.assertNotIn("injected", out)
        out = self.one("/?ref=e01%0Aok", "/", "-")
        self.assertEqual(out.count("\n"), 1)

    def test_no_ip_or_user_agent(self):
        out = self.one("/?ref=e01", "/", "e01", {"User-Agent": "SecretAgent/9.9", "X-Forwarded-For": "203.0.113.7"})
        for bad in ("SecretAgent", "127.0.0.1", "203.0.113.7"):
            self.assertNotIn(bad, out)

    def test_non_pages_log_nothing(self):
        for t in ("/health", "/healthz", "/robots.txt", "/sitemap.xml", "/llms.txt", "/assets/style.css",
                  "/assets/app.js", "/favicon.ico", "/nope.html"):
            _, out = self.get(t + "?ref=e01")
            self.assertNotIn("PV ", out, t)


if __name__ == "__main__":
    unittest.main()
