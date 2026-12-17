"""CR-surface-bug-hunt-fixes-2026-12-17: regression guards for the public pages ($0, no network, the server in memory).

- no served public page (every GET path of the page pins, city pages included) keeps a `{{...}}` placeholder;
- a served `<img>` wider than a phone (> 360 px) has a responsive rule (style.css `max-width:100%` or `width:100%`);
- the public sample PDF carries both caveats of the HTML sample (no drift) and never says "every answer used web
  search" without "on that run";
- the public sample (HTML and PDF) shows no "your city", no "siteNN.example", and the PDF no "cited 1 times";
- the small copy fixes: /more.html link text, "Divorce lawyer", /thanks.html noindex and "(optional)".
"""
import contextlib
import html as _html
import io
import os
import re
import tempfile
import unittest
from unittest import mock

import page_pins

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SITE = os.path.join(ROOT, "site")
CSS = open(os.path.join(SITE, "assets", "style.css"), encoding="utf-8").read()


def served_pages():
    """{path: html} for every 200 HTML page the server gives with every setting unset."""
    import server
    import track
    out = {}
    with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {}, clear=True), \
            mock.patch.object(server, "LOCAL_ORDERS", os.path.join(tmp, "orders")), \
            mock.patch.object(track, "data_dir", lambda: tmp), \
            contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        track.reset()
        for p in page_pins.get_paths(server, "unset"):
            status, head, body = page_pins._http(server, "GET", p)
            if status == 200 and re.search(r"^Content-Type: text/html", head, re.M | re.I):
                out[p] = body.decode("utf-8", "replace")
        track.reset()
    return out


def pdf_text(path):
    from pypdf import PdfReader
    return re.sub(r"\s+", " ", " ".join(pg.extract_text() for pg in PdfReader(path).pages))


def html_text(path):
    s = open(path, encoding="utf-8").read()
    s = re.sub(r"<style>.*?</style>", " ", s, flags=re.S)
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", s)))


class ServedPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = served_pages()

    def test_pages_are_served(self):
        self.assertIn("/city/dentists-austin-tx", self.pages)
        self.assertIn("/sample-report.html", self.pages)
        self.assertGreater(len(self.pages), 20)

    def test_no_placeholder_on_a_served_page(self):
        for p, html in self.pages.items():
            self.assertIsNone(re.search(r"\{\{[^}]*\}\}", html), p)

    def test_wide_images_have_a_responsive_rule(self):
        rules = {m.group(1) for m in re.finditer(r"img\.([\w-]+)\{[^}]*max-width:100%", CSS)}
        sample_rule = re.search(r"\.sample img\{[^}]*width:100%", CSS)
        for p, html in self.pages.items():
            for img in re.findall(r"<img\b[^>]*>", html):
                w = re.search(r'\bwidth="(\d+)"', img)
                if not w or int(w.group(1)) <= 360:
                    continue
                cls = re.search(r'\bclass="([^"]*)"', img)
                ok = bool(cls and set(cls.group(1).split()) & rules) or bool(sample_rule and "sample-report.png" in img)
                self.assertTrue(ok, f"{p}: {img}")

    def test_city_card_scales(self):
        self.assertRegex(CSS, r"img\.card-img\{[^}]*max-width:100%;height:auto")
        self.assertIn('class="card-img"', self.pages["/city/dentists-austin-tx"])


class PublicSample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = html_text(os.path.join(SITE, "sample-report.html"))
        cls.pdf = pdf_text(os.path.join(SITE, "sample-report.pdf"))

    def test_pdf_has_both_caveats_of_the_html(self):
        for caveat in ("Gemini from the model's own knowledge, without web search", "20 or more questions per assistant",
                       "This is a sample report."):
            self.assertIn(caveat, self.html)
            self.assertIn(caveat, self.pdf)

    def test_web_search_is_said_for_that_run_only(self):
        for text in (self.html, self.pdf):
            for m in re.finditer(r"every answer used web search", text, re.I):
                self.assertEqual(text[m.end():m.end() + 12], " on that run", text[m.start() - 40:m.end() + 20])

    def test_no_placeholder_looking_words(self):
        for label, text in (("html", self.html), ("pdf", self.pdf)):
            self.assertNotIn("your city", text.lower(), label)
            self.assertIsNone(re.search(r"site\d+\s*\.\s*example", text), label)
        self.assertNotRegex(self.pdf, r"\bcited 1 times\b")
        self.assertIn("Raleigh, NC", self.pdf)


class CopyFixes(unittest.TestCase):
    def read(self, n):
        return open(os.path.join(SITE, n), encoding="utf-8").read()

    def test_more_has_no_raw_path_as_link_text(self):
        self.assertIsNone(re.search(r">\s*/reserve\s*</a>", self.read("more.html")))
        self.assertIn('<a href="/reserve">the reserve page</a>', self.read("more.html"))

    def test_trade_name_and_value(self):
        for n in ("index.html", "thanks.html"):
            s = self.read(n)
            self.assertNotIn("Family law attorney", s, n)
            self.assertIn('<option value="family_law_attorney">Divorce lawyer</option>', s, n)

    def test_thanks_is_noindex_and_reference_is_optional(self):
        s = self.read("thanks.html")
        self.assertRegex(s, r'<meta name="robots" content="noindex[^"]*">')
        self.assertIn("<label>Payment reference (optional", s)


if __name__ == "__main__":
    unittest.main()
