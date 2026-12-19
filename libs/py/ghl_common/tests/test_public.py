"""ghl_common.public: robots, sitemap, llms.txt bodies, browser test and the HTML 404. Offline."""
import unittest
import xml.etree.ElementTree as ET

from ghl_common import public


class Public(unittest.TestCase):
    def test_robots(self):
        status, body, h = public.robots("https://x.example", ("/oauth/", "/health"))
        t = body.decode()
        self.assertEqual((status, h["Content-Type"]), (200, "text/plain; charset=utf-8"))
        self.assertIn("User-agent: *\nAllow: /\nDisallow: /oauth/\nDisallow: /health\n", t)
        self.assertIn("Sitemap: https://x.example/sitemap.xml", t)

    def test_sitemap_is_valid_xml(self):
        status, body, h = public.sitemap("https://x.example", ("/", "/a&b"))
        self.assertEqual((status, h["Content-Type"]), (200, "application/xml; charset=utf-8"))
        ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
        locs = [e.text for e in ET.fromstring(body).iter(ns + "loc")]
        self.assertEqual(locs, ["https://x.example/", "https://x.example/a&b"])

    def test_llms(self):
        status, body, h = public.llms("App", "Does a thing.", "https://x.example", [("Support", "/support", "help")])
        self.assertEqual((status, h["Content-Type"]), (200, "text/plain; charset=utf-8"))
        self.assertEqual(body.decode(), "# App\n\n> Does a thing.\n\n## Pages\n\n- [Support](https://x.example/support): help\n")

    def test_wants_html(self):
        self.assertTrue(public.wants_html({"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"}))
        for h in ({}, None, {"Accept": "application/json"}, {"Accept": "*/*"}):
            self.assertFalse(public.wants_html(h), h)

    def test_not_found(self):
        status, body, h = public.not_found("P <x>", home="/support", home_label="Support")
        t = body.decode()
        self.assertEqual((status, h["Content-Type"], h["Cache-Control"]), (404, "text/html; charset=utf-8", "no-store"))
        self.assertIn('<meta name="robots" content="noindex">', t)
        self.assertIn('<a href="/support">Support</a>', t)
        self.assertIn("P &lt;x&gt;", t)
