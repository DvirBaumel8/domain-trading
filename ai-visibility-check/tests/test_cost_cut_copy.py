"""CR-AVC-COST-CUT section 7: site copy. AIVIS_ROUNDS=full and 30 questions (the defaults) = every byte as before; with the
switches on no page changes. The frozen sample and the home captions are never touched."""
import glob
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "site"))
os.environ.setdefault("ORDERS_LOCAL_DIR", os.path.join(tempfile.mkdtemp(), "orders"))
import server  # noqa: E402

SITE = os.path.join(HERE, "..", "site")


def page(name):
    with open(os.path.join(SITE, name), "rb") as f:
        return f.read()


class Copy(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(os.environ)
        p.start()
        self.addCleanup(p.stop)
        for k in ("AIVIS_ROUNDS", "AIVIS_PROMPTS", "AIVIS_GEMINI_MODE"):
            os.environ.pop(k, None)

    def pages(self):
        return sorted(os.path.basename(f) for f in glob.glob(os.path.join(SITE, "*.html")))

    def test_defaults_every_page_is_byte_identical(self):
        base = {n: server.render_page(page(n)) for n in self.pages()}
        for env in ({"AIVIS_ROUNDS": "full"}, {"AIVIS_PROMPTS": "30"}, {"AIVIS_PROMPTS": "19"}, {"AIVIS_PROMPTS": "x"},
                    {"AIVIS_ROUNDS": "full", "AIVIS_PROMPTS": "30"}):
            with mock.patch.dict(os.environ, env):
                self.assertEqual(base, {n: server.render_page(page(n)) for n in self.pages()}, env)

    def test_switches_on_change_no_page(self):
        base = {n: server.render_page(page(n)) for n in self.pages()}
        for env in ({"AIVIS_ROUNDS": "adaptive"}, {"AIVIS_ROUNDS": "single"}, {"AIVIS_PROMPTS": "24"},
                    {"AIVIS_ROUNDS": "adaptive", "AIVIS_PROMPTS": "24"}):
            with mock.patch.dict(os.environ, env):
                got = {n: server.render_page(page(n)) for n in self.pages()}
            self.assertEqual(base, got, env)

    def test_the_sample_and_the_home_captions_are_untouched(self):
        with mock.patch.dict(os.environ, {"AIVIS_ROUNDS": "adaptive", "AIVIS_PROMPTS": "24"}):
            for n in ("sample-report.html", "index.html", "terms.html", "more.html", "reserve.html"):
                self.assertEqual(server.render_page(page(n)), self._plain(n), n)
            for n in ("sample-report.pdf", "../site/assets/sample-report.png"):
                self.assertTrue(os.path.exists(os.path.join(SITE, n)))

    def _plain(self, n):
        with mock.patch.dict(os.environ):
            os.environ.pop("AIVIS_ROUNDS", None)
            os.environ.pop("AIVIS_PROMPTS", None)
            return server.render_page(page(n))

    def test_a_bad_rounds_value_never_breaks_a_page(self):
        with mock.patch.dict(os.environ, {"AIVIS_ROUNDS": "twice"}):
            self.assertTrue(server.render_page(page("faq.html")))


if __name__ == "__main__":
    unittest.main()
