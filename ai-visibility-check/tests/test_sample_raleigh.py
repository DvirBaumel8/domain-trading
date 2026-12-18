"""The Raleigh sample swap (CR-avc-sample-raleigh-2026-12-04, Part A): static files only, no network."""
import hashlib, json, os, re, struct, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "site")
sys.path.insert(0, SITE)
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
import discovery  # noqa: E402
from aivis.report_pro import CSS  # noqa: E402

CAPTION = ("Real sample report (run of 4 Dec 2026): a Raleigh dental practice, name withheld. On that run all 3 AI "
           "assistants used live web search; today's paid reports ask Gemini from the model's own knowledge, without web search")


FIXTURES = os.path.join(HERE, "..", "engine", "tests", "fixtures")
PINS_PATH = os.path.join(FIXTURES, "sample-pins.json")
with open(PINS_PATH, encoding="utf-8") as _f:
    PINS = json.load(_f)
DUSANUN = "Dusanun"      # the fixture city of the golden case; it must never reach a public file
OLD_FIGURES = ("2/15", "6 / 62", "6 of 62", "56 of 62", "15 AI answers", "score 13", "13 out of 100", "claude (web-search)",
               "Zocdoc", "zocdoc")


def pdf_text():
    from pypdf import PdfReader
    return " ".join(p.extract_text() for p in PdfReader(os.path.join(SITE, "sample-report.pdf")).pages)


def png_dims():
    with open(os.path.join(SITE, "assets", "sample-report.png"), "rb") as f:
        head = f.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", head[16:24])


def public_page_texts():
    """name -> text of what each public page serves: discovery.PUBLIC_PAGES (by URL path, through the server's file
    lookup), the other pages named in the CR, llms.txt and the sitemap."""
    import server
    out = {}
    for path in list(discovery.PUBLIC_PAGES) + ["/index.html", "/more.html", "/faq.html", "/thanks.html"]:
        f = server.public_file(path)
        assert f, path
        with open(f, "rb") as fh:
            out[path] = server.render_page(fh.read()).decode("utf-8")
    out["/llms.txt"] = discovery.llms_txt("https://x.example")
    out["/sitemap.xml"] = discovery.sitemap_xml("https://x.example")
    return out


def read(*p):
    with open(os.path.join(SITE, *p), encoding="utf-8") as f:
        return f.read()


class SampleSwap(unittest.TestCase):
    def test_no_austin_in_the_sample(self):
        s = read("sample-report.html")
        self.assertNotIn("Austin", s)
        # "Practice I" is now one of the renderer's own aliases (Practice A, B, ... I, ...), so only Austin is checked

    def test_no_austin_sample_wording_on_pages(self):
        idx = read("index.html")
        for line in idx.splitlines():
            if "sample" in line.lower():
                self.assertNotIn("Austin", line)
        for text in (discovery.llms_txt(),):
            for line in text.splitlines():
                if "sample" in line.lower():
                    self.assertNotIn("Austin", line)

    def test_index_caption_is_exact_twice(self):
        self.assertEqual(read("index.html").count(CAPTION), 1)      # once (CR-avc-copy-gaps A6)

    def test_sample_counts_agree(self):
        """Every number comes from sample-pins.json (written by scripts/build_sample.py from the golden run)."""
        import re
        pins = PINS
        s, text = read("sample-report.html"), pdf_text()
        sc, tot, blank, cnt = pins["score"], pins["answers_total"], pins["answers_blank"], pins["answers_counted"]
        oth, hits, reg = pins["other_businesses"], pins["target_hits"], pins["register"]
        self.assertEqual(tot - blank, cnt)
        unconf = reg["named"] - reg["confirmed"]
        for page in (s, text):
            flat = re.sub(r"<[^>]+>", " ", page) if page is s else page
            flat = re.sub(r"\s+", " ", flat)
            self.assertIn(f"{sc} out of 100", flat)
            self.assertIn(f"{cnt} AI answers", flat)
            self.assertIn(f"{blank} answers came back empty and were not counted", flat)
            self.assertIn(f"{hits}/{cnt}", flat)
            self.assertIn(f"{oth} other businesses", flat)
            self.assertIn(f"{reg['confirmed']} of {reg['named']}", flat)
            self.assertIn(f"{unconf} of the {reg['named']} other practices", flat)
            self.assertIn(f"{pins['questions']} customer questions", flat)
            for e in pins["engines"].values():
                self.assertIn(f"{e['target_hits']}/{e['counted']} ", flat)
        self.assertIn(f"<b>{oth}</b><span>other businesses named", s)
        self.assertIn(f"while {oth} other businesses were named", s)
        self.assertIn("What was asked, question by question", s)
        table = s[s.index("What was asked, question by question"):s.index("Who AI recommends instead")]
        self.assertEqual(table.count("<tr class='qh'>"), 1)
        self.assertEqual(table.count("<tr>"), pins["questions"])          # one header row, one row per question
        self.assertNotIn("10%", s)
        self.assertNotIn("may not exist", s)
        for page in (s, text):
            for old in OLD_FIGURES:
                self.assertNotIn(old, page, old)
            self.assertNotIn(DUSANUN, page)
        self.assertNotRegex(s, r"\bscore 13\b|<b>13</b>\s*<span>out of 100")
        w, h = png_dims()
        self.assertEqual((w, h), (pins["png_width"], pins["png_height"]))
        self.assertIn(f'width="{w}" height="{h}"', read("index.html"))

    def test_sample_pins_equal_the_golden_case(self):
        import json
        with open(os.path.join(FIXTURES, "golden", "expected.json"), encoding="utf-8") as f:
            exp = json.load(f)["raleigh-dental"]
        self.assertEqual(PINS["score"], exp["score"])
        self.assertEqual(PINS["answers_counted"], exp["answers_counted"])
        self.assertEqual(PINS["other_businesses"], exp["other_businesses"])
        self.assertEqual(PINS["register"], exp["register"])

    def test_site_png_is_byte_identical_to_the_docs_asset(self):
        docs = os.path.join(HERE, "..", "..", "docs", "requests", "assets", "avc-redesign-v1-2026-12-18", "sample-report.png")
        digest = lambda path: hashlib.sha256(open(path, "rb").read()).hexdigest()
        self.assertEqual(digest(os.path.join(SITE, "assets", "sample-report.png")), digest(docs))
        self.assertEqual(digest(docs), "bdc4e7d8015bf92d4112fe53cb88499c256193c91824e704c8be90fd172edc87")

    def test_picture_is_900_wide_and_declared_so(self):
        self.assertEqual(png_dims()[0], 900)
        self.assertEqual(PINS["png_width"], 900)
        self.assertIn(f'width="900" height="{PINS["png_height"]}"', read("index.html"))

    def test_public_pages_agree_with_the_sample(self):
        import re
        pages = public_page_texts()
        self.assertGreaterEqual(len(pages), len(discovery.PUBLIC_PAGES) + 2)
        allowed = {"score": {PINS["score"]}, "answers": {PINS["answers_total"], PINS["answers_counted"], PINS["answers_blank"]},
                   "others": {PINS["other_businesses"]}}
        for name, text in pages.items():
            for old in OLD_FIGURES:
                self.assertNotIn(old, text, f"{name}: {old}")
            for sent in re.split(r"(?<=[.!?])\s+|\n", re.sub(r"<[^>]+>", " ", text)):
                if "sample" not in sent.lower():
                    continue
                for m in re.finditer(r"\bscore (?:of )?(\d+)", sent):
                    self.assertIn(int(m.group(1)), allowed["score"], f"{name}: {sent}")
                for m in re.finditer(r"(\d+) (?:AI )?answers\b", sent):
                    self.assertIn(int(m.group(1)), allowed["answers"], f"{name}: {sent}")
                for m in re.finditer(r"(\d+) other (?:businesses|practices)", sent):
                    self.assertIn(int(m.group(1)), allowed["others"], f"{name}: {sent}")

    def test_nothing_but_the_sample_shows_sample_numbers(self):
        reg = PINS["register"]
        own = (f"{PINS['target_hits']}/{PINS['answers_counted']}", f"{reg['confirmed']} of {reg['named']}",
               f"{PINS['other_businesses']} other businesses named", "1 answer each", f"{PINS['answers_total']} answers")
        for name, text in public_page_texts().items():
            if name == "/sample-report.html":
                continue
            if name in ("/", "/index.html"):           # the hero preview is the sample, labelled (CR-avc-redesign-analytics-v1 A1)
                text = re.sub(r"<!-- sample-preview: .*?<!-- /sample-preview -->", "", text, flags=re.S)
            for fig in own:
                self.assertNotIn(fig, text, f"{name}: {fig}")

    def test_build_sample_reproduces_the_public_files(self):
        sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
        import build_sample
        saved = os.environ.pop("AVC_SUPPORT_EMAIL", None)       # the public sample is built without a support address
        try:
            _, _, _, _, html, pdf, preview = build_sample.build_files()
        finally:
            if saved is not None:
                os.environ["AVC_SUPPORT_EMAIL"] = saved
        self.assertEqual(html, read("sample-report.html"))
        self.assertIn(build_sample.PREVIEW_START + preview + build_sample.PREVIEW_END, read("index.html"))
        with open(os.path.join(SITE, "sample-report.pdf"), "rb") as f:
            self.assertEqual(pdf, f.read())

    def test_archived_sample_is_not_served_or_listed(self):
        import http.client
        import threading
        import server
        arch = os.path.join(SITE, "archive", "sample-2026-12-04")
        self.assertTrue(os.path.isfile(os.path.join(arch, "sample-report.html.archived")))
        self.assertTrue(os.path.isfile(os.path.join(arch, "sample-report.pdf")))
        self.assertTrue(os.path.isfile(os.path.join(arch, "README.txt")))
        httpd = server.http.server.ThreadingHTTPServer(("127.0.0.1", 0), server.H)
        t = threading.Thread(target=lambda: httpd.serve_forever(poll_interval=0.05), daemon=True)
        t.start()
        try:
            for path in ("/archive/sample-2026-12-04/sample-report.html", "/archive/sample-2026-12-04/sample-report.pdf",
                         "/archive/sample-2026-12-04/sample-report.html.archived", "/archive/sample-2026-12-04/sample-report.png",
                         "/archive/sample-2026-12-04/README.txt", "/site/archive/sample-2026-12-04/sample-report.html"):
                c = http.client.HTTPConnection("127.0.0.1", httpd.server_address[1], timeout=10)
                c.request("GET", path)
                r = c.getresponse()
                r.read()
                c.close()
                self.assertEqual(r.status, 404, path)
        finally:
            httpd.shutdown()
            httpd.server_close()
            t.join(timeout=5)
        for text in (discovery.sitemap_xml("https://x.example"), discovery.llms_txt("https://x.example")):
            self.assertNotIn("archive", text)
        self.assertFalse([p for p in discovery.PUBLIC_PAGES if "archive" in p])
        self.assertFalse([f for f in server.PUBLIC_FILES if "archive" in f])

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
