"""R1 accuracy audit, part 3: scripts/build_accuracy_sample.py builds site/sample-accuracy.html and .pdf from a synthetic
fixture at $0 and offline. SAMPLE on every page, every cell type, the Gemini column, a correction list, fictional data only."""
import hashlib
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
sys.path.insert(0, os.path.join(HERE, "..", "engine"))
import build_accuracy_sample as B  # noqa: E402
from aivis.accuracy import matcher as M  # noqa: E402
from aivis.accuracy import texts  # noqa: E402

SITE = os.path.join(HERE, "..", "site")
GUARDED = ("urllib.request.urlopen", "socket.socket.connect", "socket.create_connection",
           "http.client.HTTPConnection.request", "http.client.HTTPSConnection.request")


def _boom(*a, **k):
    raise AssertionError("network")


def pages(data):
    from pypdf import PdfReader
    return [p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages]


def flat(s):
    return re.sub(r"\s+", " ", s).strip()


class Sample(unittest.TestCase):
    def setUp(self):
        for t in GUARDED:
            p = mock.patch(t, side_effect=_boom)
            p.start()
            self.addCleanup(p.stop)
        self.html, self.pdf, self.acc = B.build_files()

    def test_the_builder_runs_offline_and_writes_both_files(self):
        out = tempfile.mkdtemp()
        B.build(out)
        self.assertEqual(sorted(os.listdir(out)), ["sample-accuracy.html", "sample-accuracy.pdf"])

    def test_the_command_line_runs_with_every_network_call_refused(self):
        out = tempfile.mkdtemp()
        r = subprocess.run([sys.executable, os.path.join(HERE, "..", "scripts", "build_accuracy_sample.py"), "--out", out],
                           capture_output=True, text=True, env={**os.environ, "HTTP_PROXY": "http://127.0.0.1:9", "HTTPS_PROXY": "http://127.0.0.1:9"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(open(os.path.join(out, "sample-accuracy.html"), encoding="utf-8").read(), self.html)
        self.assertEqual(open(os.path.join(out, "sample-accuracy.pdf"), "rb").read(), self.pdf)

    def test_it_is_deterministic_and_the_checked_in_files_are_current(self):
        self.assertEqual(B.build_files()[:2], (self.html, self.pdf))
        self.assertEqual(open(os.path.join(SITE, "sample-accuracy.html"), encoding="utf-8").read(), self.html)
        self.assertEqual(hashlib.sha256(open(os.path.join(SITE, "sample-accuracy.pdf"), "rb").read()).hexdigest(),
                         hashlib.sha256(self.pdf).hexdigest())

    def test_sample_is_stamped_on_every_page_of_the_pdf_and_on_the_html(self):
        ps = pages(self.pdf)
        self.assertGreater(len(ps), 1)
        for i, p in enumerate(ps, 1):
            self.assertIn("SAMPLE", p, f"page {i}")
        self.assertIn("SAMPLE", self.html)
        self.assertIn("SAMPLE: ", self.html)

    def test_every_cell_type_the_gemini_column_and_the_correction_list(self):
        self.assertEqual({c["status"] for c in self.acc["cells"]}, {M.RIGHT, M.DIFFERS, M.NOT_STATED, M.COULD_NOT_TELL})
        for label in ("Right", "Differs", "Not stated", "Could not tell"):
            self.assertIn(f'<b class="status">{label}</b>', self.html)
        self.assertIn(f"<th>{texts.GEMINI_HEADER}</th>", self.html)
        self.assertIn(texts.GEMINI_NOTE, self.html)
        self.assertIn(f"<h2>{texts.CORRECT_IT_TITLE}</h2>", self.html)
        self.assertGreater(self.acc["counts"]["D"], 0)
        self.assertTrue(any(c["engine"] == "gemini" and c["status"] == M.DIFFERS for c in self.acc["cells"]))   # shown, not counted

    def test_the_headline_and_the_notice_are_the_appendix_texts(self):
        head = texts.headline(self.acc["counts"], self.acc["asked_at"])[0]
        self.assertIn(head, self.html)
        self.assertIn(texts.notice(self.acc["asked_at"]), self.html)
        self.assertIn(flat(head), flat(" ".join(pages(self.pdf))))
        self.assertIn(flat(texts.notice(self.acc["asked_at"])), flat(pages(self.pdf)[0]))

    def test_the_pdf_and_the_html_show_the_same_cell_texts(self):
        pdf_text = flat(" ".join(pages(self.pdf)))
        html_text = flat(re.sub(r"<[^>]+>", " ", self.html))
        for c in self.acc["cells"]:
            q = c["quote"] if c["status"] in (M.DIFFERS, M.COULD_NOT_TELL) and c["quote"] else c["said"]
            if q:
                self.assertIn(flat(q), pdf_text)
                self.assertIn(flat(q), html_text)

    def test_fictional_data_only(self):
        blob = self.html + " ".join(pages(self.pdf)) + repr(self.acc)
        for ph in re.findall(r"\(?\b\d{3}\)?[\s.-]?\d{3}[\s.-]\d{4}\b", blob):
            self.assertRegex(re.sub(r"\D", "", ph)[3:6] + re.sub(r"\D", "", ph)[6:], r"^55501\d\d$", ph)
        for host in re.findall(r"https?://([A-Za-z0-9.-]+)", blob):
            self.assertRegex(host, r"(^|\.)(example\.com|example\.test|example\.org|bingplaces\.com|businessconnect\.apple\.com|business\.yelp\.com)$", host)
        for em in re.findall(r"[\w.+-]+@[\w.-]+", blob):
            self.assertRegex(em, r"@example\.(test|com)$")
        self.assertNotIn("owner@example.test", self.html)       # the typed email is never in a report

    def test_no_internal_words_reach_the_buyer(self):
        text = flat(re.sub(r"<[^>]+>", " ", self.html)) + " " + flat(" ".join(pages(self.pdf)))
        self.assertIsNone(re.search(r"\bFACTS\b", text))
        self.assertIsNone(re.search(r"\bblock\b", text, re.I))


if __name__ == "__main__":
    unittest.main()
