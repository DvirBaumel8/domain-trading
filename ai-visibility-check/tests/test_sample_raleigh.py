"""The Raleigh sample swap (CR-avc-sample-raleigh-2026-12-04, Part A): static files only, no network."""
import os, struct, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "site")
sys.path.insert(0, SITE)
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
import discovery  # noqa: E402
from aivis.report_pro import CSS  # noqa: E402

CAPTION = "Real sample report: a Raleigh dental practice, 3 AI assistants with live web search, name withheld"


def read(*p):
    with open(os.path.join(SITE, *p), encoding="utf-8") as f:
        return f.read()


class SampleSwap(unittest.TestCase):
    def test_no_austin_or_practice_i_in_the_sample(self):
        s = read("sample-report.html")
        self.assertNotIn("Austin", s)
        self.assertNotIn("Practice I", s)

    def test_no_austin_sample_wording_on_pages(self):
        idx = read("index.html")
        for line in idx.splitlines():
            if "sample" in line.lower():
                self.assertNotIn("Austin", line)
        for text in (read("agency.html"), discovery.llms_txt()):
            for line in text.splitlines():
                if "sample" in line.lower():
                    self.assertNotIn("Austin", line)

    def test_index_caption_is_exact_twice(self):
        self.assertEqual(read("index.html").count(CAPTION), 2)

    def test_sample_counts_agree(self):
        import re
        s = read("sample-report.html")
        self.assertIn("<b>48</b><span>other businesses named", s)
        self.assertIn("Top 6 of 48", s)
        self.assertIn("while 48 other businesses were named", s)
        self.assertIn("<b>6 / 62</b>", s)
        m = re.search(r"(\d+) of (\d+) business-name mentions", s)
        self.assertEqual((int(m.group(1)), int(m.group(2))), (62 - 6, 62))
        self.assertNotIn("10%", s)
        self.assertNotIn("may not exist", s)

    def test_picture_is_900_wide_and_declared_so(self):
        with open(os.path.join(SITE, "assets", "sample-report.png"), "rb") as f:
            head = f.read(24)
        self.assertEqual(head[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", head[16:24]), (900, 1596))
        self.assertIn('width="900" height="1596"', read("index.html"))

    def test_pdf_is_a_pdf(self):
        with open(os.path.join(SITE, "sample-report.pdf"), "rb") as f:
            self.assertEqual(f.read(4), b"%PDF")

    def test_sample_page_edits(self):
        s = read("sample-report.html")
        self.assertIn('<script src="assets/ref.js"></script></body>', s)
        self.assertIn("official registers where one exists (dentists, orthodontists, chiropractors), e.g. the US NPI registry", s)

    def test_sample_has_the_renderers_mobile_block(self):
        blk = CSS[CSS.index("@media(max-width:640px)"):CSS.index("@page")].strip()
        self.assertIn(blk, read("sample-report.html"))


if __name__ == "__main__":
    unittest.main()
