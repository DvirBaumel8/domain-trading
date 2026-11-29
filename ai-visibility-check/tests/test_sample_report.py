"""Display-copy contract for the frozen public sample report (html, pdf, png in lockstep).

Offline only. The PDF is read with pypdf. The PNG is read as a raster:
  1. `tesseract` (subprocess) on a 2x upscaled copy, if installed;
  2. otherwise the page is screenshotted from the HTML with headless Chrome/Chromium and
     compared pixel-wise to the PNG (a real raster check that the PNG shows this HTML);
  3. if neither tool exists the test FAILS (never skips).
"""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
HTML = SITE / "sample-report.html"
PDF = SITE / "sample-report.pdf"
PNG = SITE / "assets" / "sample-report.png"
REPORT_PRO = ROOT / "engine" / "aivis" / "report_pro.py"

BANNED = ("pollinations", "model-memory")


def norm(t):
    return re.sub(r"\s+", " ", t.replace("–", "-")).strip().lower()


def html_text():
    raw = HTML.read_text(encoding="utf-8")
    body = re.sub(r"<script.*?</script>|<style.*?</style>", " ", raw, flags=re.S)
    return raw, re.sub(r"<[^>]+>", " ", body)


def pdf_text():
    from pypdf import PdfReader

    r = PdfReader(str(PDF))
    return r, "\n".join(p.extract_text() for p in r.pages)


def _browser():
    for b in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        if shutil.which(b):
            return shutil.which(b)
    return None


def _png_ocr():
    from PIL import Image

    im = Image.open(PNG).convert("L")
    im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "x.png"
        im.save(p)
        out = subprocess.run(["tesseract", str(p), "-", "--psm", "4"], capture_output=True, text=True, check=True)
    return out.stdout


def _png_vs_html_screenshot_diff():
    from PIL import Image, ImageChops, ImageStat

    br = _browser()
    assert br, "need tesseract or a headless Chrome/Chromium to read the PNG raster"
    png = Image.open(PNG).convert("RGB")
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "s.png"
        subprocess.run([br, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                        f"--window-size=900,{png.height + 200}", f"--screenshot={out}", HTML.as_uri()],
                       capture_output=True, check=True, timeout=120)
        shot = Image.open(out).convert("RGB").crop((0, 0, 900, png.height))
    return ImageStat.Stat(ImageChops.difference(png, shot).convert("L")).mean[0]


# Phrases every one of the three files must show (compared normalised).
REQUIRED = [
    "91 of 104",
    "0/20",
    "local competitors named instead",
    "12%",
    "of named businesses matched an official register",
    "25 nov 2026",
    "answering from memory (no web search)",
]


def test_html_contract():
    raw, text = html_text()
    low = raw.lower()
    for b in BANNED:
        assert b not in low
    assert "out of 100" not in low
    n = norm(text)
    for p in REQUIRED:
        assert p in n, p
    assert "<b>0/20</b><span>answers that named this business</span>" in raw
    assert "<b>8</b><span>local competitors named instead</span>" in raw
    assert "<b>12%</b><span>of named businesses matched an official register</span>" in raw
    assert "one AI model answering from memory (no web search)" in raw
    assert "Engines: Free AI model, answering from memory (no web search)." in raw
    assert "<td>Free AI model</td><td>answering from memory (no web search)</td>" in raw
    assert raw.index("Example answer") < raw.index("91 of 104") < raw.index("Likely reasons")
    assert "13 of 104" not in raw and "13 matched" not in raw


def _assert_only_practice_letters(text):
    rest = text.replace("Sample Dental Practice", "")
    names = set(re.findall(r"Practice\s+(\w+)", rest))
    assert names <= set("ABCDEFGHIJKL"), names


def test_html_names_only_practice_letters():
    _, text = html_text()
    _assert_only_practice_letters(text)
    assert not re.search(r"\bDr\.|\bDDS\b|\bDMD\b", text)


def test_pdf_contract():
    r, text = pdf_text()
    assert len(r.pages) == 1
    meta = " ".join(str(v) for v in (r.metadata or {}).values())
    low = (text + " " + meta).lower()
    for b in BANNED:
        assert b not in low
    assert "out of 100" not in low
    n = norm(text)
    for p in REQUIRED:
        assert p in n, p
    assert re.search(r"(^|\s)8(\s|$)", n)
    _assert_only_practice_letters(text)


def test_png_contract():
    from PIL import Image

    im = Image.open(PNG)
    assert im.width == 900 and im.height <= 1900
    meta = " ".join(str(v) for v in im.info.values()).lower()
    data = PNG.read_bytes().lower()
    for b in BANNED:
        assert b not in meta
        assert b.encode() not in data
    if shutil.which("tesseract"):
        n = norm(_png_ocr())
        for b in BANNED:
            assert b not in n
        assert "out of 100" not in n
        for p in REQUIRED:
            assert p in n, p
        assert re.search(r"(^|\s)8(\s|$)", n)
    else:
        # No OCR: the PNG must be pixel-equivalent to a screenshot of the HTML (which the
        # HTML test proves carries the contract strings).
        assert _png_vs_html_screenshot_diff() < 3.0


def test_paid_report_untouched():
    src = REPORT_PRO.read_text(encoding="utf-8")
    assert "<span>out of 100<br>AI visibility</span>" in src
    assert "class='gauge'" in src
