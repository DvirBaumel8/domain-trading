"""CR-chrome-ext-store-assets: the Chrome extension privacy page. Offline: loopback test server only."""
import http.client, os, unittest
from server_base import ServerCase
import server

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(os.path.dirname(HERE), "site")
ASSET = os.path.join(os.path.dirname(os.path.dirname(HERE)), "docs", "requests", "assets",
                     "chrome-ext-store-privacy-2026-12-10", "chrome-ext-privacy.html")
SWITCHES = ("AVC_TRACK", "AVC_TRACK_INTERNAL", "AVC_FREEMIUM_UI", "AIVIS_PREVIEW")
PHRASES = [
    "Effective date: 16 December 2026",
    "Published by Answer Tracker AI.",
    "All of this happens in your browser.",
    "It does not send the page, its address or anything about you to us or to anyone else, and it stores nothing.",
    "ref=ext-chrome",
    "The use of information received from Google APIs will adhere to the Chrome Web Store User Data Policy, including the Limited Use requirements.",
    # CR-chrome-ext-privacy-edits-and-e2e-signoff: the six strings that must match the store privacy form and the manifest
    "page address (URL)",
    "the page content (its HTML)",
    "up to three same-site files",
    '"Website content"',
    '"Web history"',
    "information received from Google APIs",
    'Contact: <a href="mailto:support@example.com">support@example.com</a>',
]


class ChromeExtPrivacy(ServerCase):
    def setUp(self):
        saved = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(saved)))
        for k in SWITCHES:
            os.environ.pop(k, None)

    def get(self, path):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            c.request("GET", path)
            r = c.getresponse()
            return r.status, r.getheader("Content-Type") or "", r.read().decode("utf-8", "replace")
        finally:
            c.close()

    def test_p1_served(self):
        status, ctype, _ = self.get("/chrome-ext-privacy.html")
        self.assertEqual(status, 200)
        self.assertTrue(ctype.startswith("text/html"), ctype)
        self.assertEqual(self.get("/chrome-ext-privacy")[0], 404)

    def test_p2_same_file(self):
        import re
        with open(os.path.join(SITE, "chrome-ext-privacy.html"), "rb") as a, open(ASSET, "rb") as b:
            # the store copy carries the real address; the site file holds the token (the repo holds no contact details)
            asset = re.sub(rb"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", b"{{SUPPORT_EMAIL}}", b.read())
            self.assertEqual(a.read(), asset)

    def test_p3_text(self):
        _, _, body = self.get("/chrome-ext-privacy.html")
        for p in PHRASES:
            self.assertIn(p, body)
        self.assertNotIn("{{", body)

    def test_p5_no_old_wording_and_permissions_named(self):
        import json
        _, _, body = self.get("/chrome-ext-privacy.html")
        for gone in ("three public files on the same website", "Chrome APIs"):
            self.assertNotIn(gone, body)
        with open(os.path.join(os.path.dirname(os.path.dirname(HERE)), "chrome-ext", "manifest.json")) as f:
            manifest = json.load(f)
        # activeTab: read only on a click; scripting: the page read; nothing more may be asked for than the page says
        self.assertEqual(sorted(manifest["permissions"]), ["activeTab", "scripting"])
        self.assertNotIn("host_permissions", manifest)
        self.assertIn("only when you click its icon", body)

    def test_p4_no_script_with_switches_off(self):
        _, _, body = self.get("/chrome-ext-privacy.html")
        self.assertNotIn("<script", body)
        self.assertNotIn("track.js", body)

    def test_p5_not_linked(self):
        for name in ("index.html", "more.html", "privacy.html"):
            with open(os.path.join(SITE, name), "rb") as fh:
                self.assertNotIn("chrome-ext-privacy", server.render_page(fh.read()).decode())


if __name__ == "__main__":
    unittest.main()
