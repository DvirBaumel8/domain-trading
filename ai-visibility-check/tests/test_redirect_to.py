"""AIVIS_REDIRECT_TO (Render cutover 301) and AIVIS_PUBLIC_BASE_URL self-links. Loopback only."""
import http.client, io, os, sys, unittest, unittest.mock
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "site"))
import server_base
import server, discovery

NEW = "https://check.answertrackerai.com"
SSLIP = "avc.92.4.213.108.sslip.io"


class Base(server_base.ServerCase):
    def setUp(self):
        saved = {k: os.environ.pop(k, None) for k in ("AIVIS_REDIRECT_TO", "AIVIS_PUBLIC_BASE_URL")}
        self.addCleanup(lambda: [os.environ.__setitem__(k, v) if v is not None else os.environ.pop(k, None)
                                 for k, v in saved.items()])
        server._redirect_bad_seen.clear()

    def req(self, method, target, headers=None, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            c.request(method, target, body=body, headers=headers or {})
            r = c.getresponse()
            return r.status, r.getheader("Location"), r.read()
        finally:
            c.close()


class Redirect(Base):
    def setUp(self):
        super().setUp()
        os.environ["AIVIS_REDIRECT_TO"] = NEW

    def test_get_with_query(self):
        s, loc, _ = self.req("GET", "/agency.html?ref=e01")
        self.assertEqual((s, loc), (301, NEW + "/agency.html?ref=e01"))

    def test_root_nested_and_trailing_slash(self):
        os.environ["AIVIS_REDIRECT_TO"] = NEW + "/"
        self.assertEqual(self.req("GET", "/")[:2], (301, NEW + "/"))
        self.assertEqual(self.req("GET", "/agency/p/tok/x?a=1&b=")[:2], (301, NEW + "/agency/p/tok/x?a=1&b="))
        self.assertEqual(self.req("GET", "/x?")[1], NEW + "/x?")

    def test_head(self):
        s, loc, body = self.req("HEAD", "/privacy.html?x=1")
        self.assertEqual((s, loc, body), (301, NEW + "/privacy.html?x=1", b""))

    def test_host_headers_ignored(self):
        h = {"Host": "evil.example", "X-Forwarded-Host": "evil.example", "X-Forwarded-Proto": "http"}
        self.assertEqual(self.req("GET", "/a?next=//evil.example", h)[1], NEW + "/a?next=//evil.example")
        self.assertEqual(self.req("GET", "http://evil.example/a?b=1", h)[1], NEW + "/a?b=1")
        s, loc, _ = self.req("GET", "//evil.example/x", h)
        self.assertTrue(loc.startswith(NEW + "/"), loc)

    def test_health_exempt(self):
        for p in ("/health", "/healthz"):
            s, loc, body = self.req("GET", p)
            self.assertEqual((s, loc), (200, None), p)
            self.assertTrue(body.startswith(b"{"))

    def test_post_and_delete_not_redirected(self):
        for m, p in (("POST", "/api/polar/webhook"), ("POST", "/api/check"), ("POST", "/api/reserve"),
                     ("POST", "/api/intake"), ("POST", "/agency/claim"), ("POST", "/agency/p/tok/x"),
                     ("DELETE", "/api/reservations/1")):
            s, loc, _ = self.req(m, p, {"Content-Length": "2", "Content-Type": "application/json"}, b"{}")
            self.assertNotEqual(s, 301, (m, p))
            self.assertIsNone(loc, (m, p))

    def test_no_pv_line(self):
        printed = []
        with unittest.mock.patch.object(server, "print", lambda *a, **k: printed.append(a), create=True):
            self.assertEqual(self.req("GET", "/?ref=e01")[0], 301)
        self.assertEqual(printed, [])


class Ignored(Base):
    def test_unset(self):
        self.assertEqual(self.req("GET", "/")[:2], (200, None))

    def test_invalid_values(self):
        for bad in ("http://example.com", "https://example.com/path", "javascript:alert(1)", "/relative",
                    "garbage", "https://u:p@example.com", "https://example.com?x=1", "https://example.com#f",
                    "https://example.com//"):
            os.environ["AIVIS_REDIRECT_TO"] = bad
            err = io.StringIO()
            with unittest.mock.patch.object(sys, "stderr", err):
                s, loc, _ = self.req("GET", "/", {"Host": "evil.example"})
                self.req("GET", "/")
            self.assertEqual((s, loc), (200, None), bad)
            self.assertEqual(err.getvalue().count("AIVIS_REDIRECT_TO ignored"), 1, bad)  # logged once


class PublicBase(Base):
    def test_env_wins_over_sslip_host(self):
        os.environ["AIVIS_PUBLIC_BASE_URL"] = NEW
        h = {"Host": SSLIP}
        for p in ("/", "/agency.html", "/robots.txt", "/sitemap.xml", "/llms.txt", "/privacy.html"):
            s, _, body = self.req("GET", p, h)
            self.assertEqual(s, 200, p)
            self.assertNotIn(b"sslip.io", body, p)
        self.assertIn(f'"url":"{NEW}/"'.encode(), self.req("GET", "/", h)[2])       # JSON-LD
        trade = self.trade_path()
        page = self.req("GET", trade, h)
        self.assertEqual(page[0], 200)
        self.assertNotIn(b"sslip.io", page[2])
        self.assertIn(f'rel="canonical" href="{NEW}/for/'.encode(), page[2])
        self.assertIn(f"Sitemap: {NEW}/sitemap.xml".encode(), self.req("GET", "/robots.txt", h)[2])
        self.assertIn(f"{NEW}/".encode(), self.req("GET", "/sitemap.xml", h)[2])
        self.assertIn(f'property="og:url" content="{NEW}/for/'.encode(), page[2])

    def trade_path(self):
        import re
        m = re.search(r'/for/[a-z0-9-]+', discovery.sitemap_xml("https://x.example"))
        return m.group(0)

    def test_unset_uses_host(self):
        h = {"Host": SSLIP}
        s, _, body = self.req("GET", "/robots.txt", h)
        self.assertIn(f"Sitemap: https://{SSLIP}/sitemap.xml".encode(), body)

    def test_invalid_env_does_not_fall_back_to_host(self):
        os.environ["AIVIS_PUBLIC_BASE_URL"] = "https://x.example/path"
        self.assertNotIn(b"sslip.io", self.req("GET", "/sitemap.xml", {"Host": SSLIP})[2])


if __name__ == "__main__":
    unittest.main()
