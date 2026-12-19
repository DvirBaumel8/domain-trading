import os, tempfile, unittest

from ghl_common import legal


class Legal(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        for p in ("privacy", "terms", "support"):
            with open(os.path.join(self.dir, p + ".html"), "w") as f:
                f.write(f"<p>{p} {{{{SUPPORT_EMAIL}}}}</p>")
        self.saved = os.environ.pop("X_SUPPORT_EMAIL", None)

    def tearDown(self):
        os.environ.pop("X_SUPPORT_EMAIL", None)
        if self.saved is not None:
            os.environ["X_SUPPORT_EMAIL"] = self.saved

    def serve(self, parts):
        return legal.serve(parts, self.dir, "X_SUPPORT_EMAIL")

    def test_503_when_unset_or_not_an_address(self):
        self.assertEqual(self.serve(["privacy"])[0], 503)
        os.environ["X_SUPPORT_EMAIL"] = "nope"
        self.assertEqual(self.serve(["privacy"])[0], 503)

    def test_page_filled_and_headers(self):
        os.environ["X_SUPPORT_EMAIL"] = "help@example.com"
        status, body, h = self.serve(["terms"])
        self.assertEqual((status, body), (200, b"<p>terms help@example.com</p>"))
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        self.assertIn("default-src 'none'", h["Content-Security-Policy"])

    def test_home_redirects_and_unknown_page_is_404(self):
        self.assertEqual(self.serve([])[0::2], (302, {"Location": "/support", "Cache-Control": "public, max-age=300"}))
        os.environ["X_SUPPORT_EMAIL"] = "help@example.com"
        self.assertEqual(self.serve(["../etc"])[0], 404)

    def test_fixed_address_wins_over_env(self):
        os.environ["X_SUPPORT_EMAIL"] = "other@example.com"
        status, body, _ = legal.serve(["support"], self.dir, "X_SUPPORT_EMAIL", email=legal.SUPPORT_EMAIL)
        self.assertEqual((status, body), (200, b"<p>support support@answertrackerai.com</p>"))
