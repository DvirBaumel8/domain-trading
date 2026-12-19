"""CR-distribution Part B (robots, sitemap, llms.txt); CR-pass1-sweep B1-B4 = CR-pass2 G2; CR-pass2 H9. Offline (NoNetwork)."""
import http.client, json, os, re, threading
import xml.etree.ElementTree as ET

from tests.base import Base, NoNetwork, app

HERE = os.path.dirname(os.path.abspath(__file__))
BROWSER = {"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"}
FORBIDDEN = re.compile(r"highlevel|high level|\bghl\b|sub-?account|agenc|location|leadconnector", re.I)
SECRETISH = re.compile(r"sk-|secret|token|api[_ ]key|cost|spend|live_ai|live_billing|ai_ready|warnings|AUDIT_|gmail|\$\d", re.I)


def get(path, headers=None, query=None):
    return app.route("GET", path, query or {}, headers or {}, b"", None)


class TestSiteFiles(NoNetwork, Base):
    def test_robots(self):
        status, page = get("/robots.txt")
        t = page.body.decode()
        self.assertEqual((status, page.headers["Content-Type"]), (200, "text/plain; charset=utf-8"))
        for p in ("/oauth/", "/setup/", "/f/", "/r/", "/action/", "/cron/", "/trigger/", "/usage/", "/webhooks/", "/api/", "/health"):
            self.assertIn(f"\nDisallow: {p}\n", t)
        self.assertIn("Sitemap: https://audit.example/sitemap.xml", t)

    def test_sitemap_lists_only_200_html_pages(self):
        status, page = get("/sitemap.xml")
        self.assertEqual((status, page.headers["Content-Type"]), (200, "application/xml; charset=utf-8"))
        ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        locs = [e.text for e in ET.fromstring(page.body).iter(ns + "loc")]
        self.assertEqual(locs, ["https://audit.example" + p for p in ("/support", "/privacy", "/terms")])
        for u in locs:
            s, p = get(u[len("https://audit.example"):])
            self.assertEqual((s, p.headers["Content-Type"]), (200, "text/html; charset=utf-8"), u)
            self.assertNotIn(b"noindex", p.body, u)
        self.assertEqual(get("/")[0], 302)                     # / is a redirect, so it is not listed

    def test_llms(self):
        os.environ.update(AUDIT_GEMINI_API_KEY="gm-key-1", AUDIT_CRON_SECRET="cr0n-2", AUDIT_LIVE_AI="1")
        status, page = get("/llms.txt")
        t = page.body.decode()
        self.assertEqual((status, page.headers["Content-Type"]), (200, "text/plain; charset=utf-8"))
        self.assertTrue(t.startswith("# AI Visibility Prospect Audit\n"))
        for p in ("/support", "/privacy", "/terms"):
            self.assertIn(f"(https://audit.example{p})", t)
        self.assertIsNone(SECRETISH.search(t), SECRETISH.search(t) and SECRETISH.search(t).group(0))
        self.assertIsNone(FORBIDDEN.search(t))
        self.assertNotRegex(t.lower(), r"approved|certified|official")


class TestSuccessPage(NoNetwork, Base):
    def test_static_honest_noindex(self):
        status, page = get("/oauth/success", query={"code": ["the-code-xyz"], "locationId": ["loc-xyz"]})
        body = page.body.decode()
        self.assertEqual((status, page.headers["Content-Type"]), (200, "text/html; charset=utf-8"))
        self.assertIn('<meta name="robots" content="noindex">', body)
        self.assertIn("If you just installed AI Visibility Prospect Audit", body)
        self.assertIn("support@answertrackerai.com", body)
        self.assertNotIn("{{", body)
        for leak in ("the-code-xyz", "loc-xyz", "t3cret", "s3cret"):
            self.assertNotIn(leak, body)
        self.assertIsNone(FORBIDDEN.search(body))
        self.assertNotRegex(body, r"<script|logo|colours|webhook")

    def test_install_redirect_target_exists(self):
        import install
        self.assertIn('"/oauth/success"', open(install.__file__).read())
        self.assertEqual(get("/oauth/success")[0], 200)


class TestNoUnbuiltSettings(Base):
    """CR-pass1-sweep B1 = CR-pass2 G2: no claim that the installer sets a brand, logo, colours, own webhook or limits."""
    def test_pages_and_listing(self):
        texts = {n: get("/" + n)[1].body.decode() for n in ("terms", "privacy", "support")}
        with open(os.path.join(HERE, "..", "listing", "LISTING.md"), encoding="utf-8") as f:
            texts["LISTING.md"] = f.read()
        for name, t in texts.items():
            low = t.lower()
            for claim in ("logo", "colours", "colors", "own webhook", "webhook address", "you set a daily", "can set daily"):
                self.assertNotIn(claim, low, f"{claim!r} in {name}")
        self.assertIn("Daily and monthly limits on the number of checks apply to each account.", texts["terms"])


class TestHealth(Base):
    def test_public_health_has_no_flags(self):
        os.environ["AUDIT_CRON_SECRET"] = "cr0n"
        for h in ({}, {"Authorization": "Bearer wrong"}, {"X-Cron-Secret": "cr0n"}):
            status, body = get("/health", h)
            self.assertEqual((status, set(body)), (200, {"ok", "version"}), h)

    def test_flags_behind_the_cron_bearer(self):
        os.environ["AUDIT_CRON_SECRET"] = "cr0n"
        status, body = get("/health", {"Authorization": "Bearer cr0n"})
        self.assertEqual(status, 200)
        self.assertEqual(body["live_ai"], False)
        self.assertIn("warnings", body)
        self.assertNotIn("cr0n", json.dumps(body))
        os.environ.pop("AUDIT_CRON_SECRET")
        self.assertEqual(set(get("/health", {"Authorization": "Bearer "})[1]), {"ok", "version"})


class TestBrowser404(NoNetwork, Base):
    def test_old_form_and_report_links(self):
        for path in ("/f/no-such-installer", "/r/no-such-scan"):
            status, page = get(path, BROWSER, {"k": ["x"]})
            body = page.body.decode()
            self.assertEqual((status, page.headers["Content-Type"]), (404, "text/html; charset=utf-8"), path)
            self.assertIn('href="/support"', body)
            self.assertIn("noindex", body)
            self.assertNotIn("no-such", body)
        self.assertEqual(get("/f/no-such-installer")[1]["error"]["code"], "unknown_form")     # API clients keep JSON
        self.assertEqual(get("/r/no-such-scan")[1]["error"]["code"], "not_found")

    def test_unknown_page_html_api_json(self):
        status, page = get("/no-such-page", BROWSER)
        self.assertEqual((status, page.headers["Content-Type"]), (404, "text/html; charset=utf-8"))
        status, body = get("/api/nope", BROWSER)
        self.assertEqual((status, body["error"]["code"]), (404, "not_found"))
        self.assertEqual(get("/no-such-page")[1]["error"]["code"], "not_found")


class TestLive(Base):
    def test_http_types_once_and_head(self):
        httpd = app.http.server.ThreadingHTTPServer(("127.0.0.1", 0), app.H)
        threading.Thread(target=lambda: httpd.serve_forever(poll_interval=0.05), daemon=True).start()
        try:
            want = {"/robots.txt": "text/plain; charset=utf-8", "/sitemap.xml": "application/xml; charset=utf-8",
                    "/llms.txt": "text/plain; charset=utf-8", "/oauth/success": "text/html; charset=utf-8",
                    "/support": "text/html; charset=utf-8"}
            for path, ctype in want.items():
                for method in ("GET", "HEAD"):
                    c = http.client.HTTPConnection("127.0.0.1", httpd.server_address[1])
                    c.request(method, path)
                    r = c.getresponse()
                    raw = r.read()
                    types = [v for k, v in r.getheaders() if k.lower() == "content-type"]
                    c.close()
                    self.assertEqual((r.status, types), (200, [ctype]), (method, path))
                    if method == "HEAD":
                        self.assertEqual(raw, b"")
        finally:
            httpd.shutdown(); httpd.server_close()
