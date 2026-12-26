"""The live default: nothing free is offered or run (Dvir, 26 Dec 2026)."""
import json, os, re, threading, unittest, urllib.error, urllib.request
from http.server import ThreadingHTTPServer
from unittest import mock

import server, discovery, crawler_check

FREE = re.compile(r"[^<>\n]{0,60}\bfree\b[^<>\n]{0,60}", re.I)
ALLOWED = ("free-model",       # refunds: we never swap a paid run for a free model
           "ree check:")       # privacy: what happened to details from checks run before the change


class PaidOnly(unittest.TestCase):
    ENV = {"AIVIS_AGENCY": "1", "AVC_TOOLS_CRAWLER_CHECK": "1"}

    def setUp(self):
        env = mock.patch.dict(os.environ, self.ENV)
        env.start(); self.addCleanup(env.stop)
        os.environ.pop("AVC_FREE_CHECK", None)
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close); self.addCleanup(self.srv.shutdown)

    def call(self, path, data=None):
        url = f"http://127.0.0.1:{self.srv.server_port}{path}"
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_no_public_page_offers_anything_free(self):
        trades = [f"/for/{s}" for s, _ in discovery.trades()]
        paths = [*discovery.PUBLIC_PAGES, *trades, *discovery.city_paths(), "/agency.html", "/llms.txt"]
        for p in paths:
            with self.subTest(p):
                code, html = self.call(p)
                self.assertEqual(code, 200)
                html = re.sub(r"<!--.*?-->", "", html, flags=re.S)
                self.assertEqual([m for m in FREE.findall(html) if not any(a in m for a in ALLOWED)], [])
                self.assertNotIn("#check", html)
                self.assertNotIn('id="checkform"', html)

    def test_home_still_sells_and_shows_the_sample(self):
        html = self.call("/")[1]
        self.assertIn('href="#buy">Get the full report</a>', html)
        self.assertIn('id="buy"', html)
        self.assertIn("sample-report.html", html)
        self.assertIn("$149", html)

    def test_the_check_api_is_closed_and_calls_nobody(self):
        with mock.patch.object(server, "free_job") as job, mock.patch.object(server, "instant") as inst:
            code, body = self.call("/api/check", json.dumps({"business": "A", "city": "Austin, TX", "niche": "dentist"}).encode())
        self.assertEqual(code, 410)
        self.assertIn("ended", json.loads(body)["error"])
        job.assert_not_called(); inst.assert_not_called()

    def test_the_free_tool_is_closed(self):
        self.assertFalse(crawler_check.on())
        self.assertEqual(self.call("/tools/ai-crawler-check")[0], 404)

    def test_switch_brings_it_back(self):
        with mock.patch.dict(os.environ, {"AVC_FREE_CHECK": "1"}):
            self.assertIn('id="checkform"', self.call("/")[1])
            self.assertTrue(crawler_check.on())


if __name__ == "__main__":
    unittest.main()
