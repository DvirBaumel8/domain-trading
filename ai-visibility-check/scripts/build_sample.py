#!/usr/bin/env python3
"""Build the public sample report from golden case `raleigh-dental` (CR-avc-r1m1, $0, stored answers, no network).

  python3 ai-visibility-check/scripts/build_sample.py [--png]

Writes site/sample-report.html, site/sample-report.pdf, the hero preview in site/index.html (between its markers) and
engine/tests/fixtures/sample-pins.json, and prints the
pins. With --png it also makes site/assets/sample-report.png with a headless Chrome/Chromium (900 px wide, full
page height) and sets the <img> size in site/index.html from the real picture. Without --png the PNG is read as it is.
Re-running on unchanged inputs gives byte-identical HTML, PDF and pins.
"""
import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import golden  # noqa: E402  (loads the case the same way golden.py does)

ROOT = os.path.normpath(os.path.join(HERE, ".."))
SITE = os.path.join(ROOT, "site")
PNG = os.path.join(SITE, "assets", "sample-report.png")
PINS = os.path.join(golden.FIX, "sample-pins.json")
CASE = "raleigh-dental"
LABEL = "A general dental practice in Raleigh, NC"     # the public label; the fixture city never appears
CITY = "Raleigh, NC"     # shown where the fixture city was (not "your city"); the fixture city never appears
WIDTH = 900
RUN_NOTE = ("Real run on 4 Dec 2026 for a real general dental practice in Raleigh, NC (its name is withheld): "
            "three AI assistants (ChatGPT, Gemini, Claude), all three with live web search on that run, 5 customer questions, "
            "1 answer each (15 answers; 2 came back empty and are not counted), names checked against the US NPI registry. "
            "The practice was picked after the run from the businesses the AI named. Today's paid reports ask ChatGPT and "
            "Claude with web search and Gemini from the model's own knowledge, without web search. A paid report asks "
            "{q} or more questions per assistant, so its ranges are much tighter.")
REG_WORDING = ("checked against official registers (e.g. the US NPI registry)",
               "checked against official registers where one exists (dentists, orthodontists, chiropractors), e.g. the US NPI registry")
REF_TAG = '<script src="assets/ref.js"></script></body>'
# The home hero's mini report (CR-avc-redesign-analytics-v1 A1): the sample facts, in body-size text, never collapsed.
# The Gemini sentence is the exact words server.GEMINI_TODAY_MEMORY[0] swaps at serve time when AIVIS_GEMINI_MODE is not memory.
PREVIEW_FACTS = (
    "This is a sample: a real run of 4 Dec 2026 for a dental practice in Raleigh, NC, name withheld. "
    "The practice was picked after the run from the businesses the AI named.",
    "On that run all 3 AI assistants used live web search; today's paid reports ask Gemini from the model's own "
    "knowledge, without web search.",
    "A paid report asks more questions, with repeats, so its numbers will differ from this sample.",
    "{blank} of the {total} answers came back empty and were not counted.",
)
PREVIEW_START, PREVIEW_END = "<!-- sample-preview: made by scripts/build_sample.py -->", "<!-- /sample-preview -->"


def make_result():
    from aivis.audit import result_from_saved
    from aivis.niches import get_niche
    case = next(c for c in golden.load_cases() if c["id"] == CASE)
    fx, answers, roster = golden.load_answers(case)
    result = result_from_saved(get_niche(case["niche"]), fx["city"], case["target"], answers, roster,
                               run_findings=False)     # the public free sample keeps its generic findings (R3-3 is for paid reports)
    result.score.competitors = sorted(result.score.competitors, key=lambda c: (-c[1], c[0]))   # as golden.py
    return case, fx, answers, result


def build_files():
    from aivis import report_pdf, report_pro
    case, fx, answers, result = make_result()
    from aivis.config import PROMPTS_RANGE
    q = PROMPTS_RANGE[0]          # true for every AIVIS_PROMPTS / AIVIS_ROUNDS setting (CR 4a): the floor, never 30 x 2
    note = RUN_NOTE.format(q=q)
    html = report_pro.render(result, sample=True, anonymize=True, target_label=LABEL, run_note=note, date=golden.DATE,
                             city_label=CITY)
    if "</body>" not in html:
        raise RuntimeError("renderer output has no </body>")
    # the two page edits the site keeps on its sample: the qualified register claim (test_site_wording) and the ref tag
    if REG_WORDING[0] not in html:
        raise RuntimeError("the renderer's register wording changed; update REG_WORDING")
    html = html.replace(REG_WORDING[0], REG_WORDING[1], 1).replace("</body>", REF_TAG, 1)
    undo = golden._fixed_pdf_date()
    try:
        pdf = report_pdf.build(result, golden.DATE, "AI Visibility Check", anonymize=True, target_label=LABEL,
                               run_note=note, city_label=CITY)
    finally:
        undo()
    blank = result.score.blank_answers
    facts = [f.format(blank=blank, total=result.score.total_answers + blank) for f in PREVIEW_FACTS if blank or "{blank}" not in f]
    preview = report_pro.preview_card(result, LABEL, CITY, facts)
    return case, fx, answers, result, html, pdf, preview


def set_preview(preview):
    """Write the hero preview between its two markers in site/index.html."""
    path = os.path.join(SITE, "index.html")
    with open(path, encoding="utf-8") as f:
        s = f.read()
    a, b = s.find(PREVIEW_START), s.find(PREVIEW_END)
    if a < 0 or b < a:
        raise RuntimeError("index.html has no sample-preview markers")
    new = s[:a + len(PREVIEW_START)] + preview + s[b:]
    if new != s:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(path + " is not a PNG")
    return struct.unpack(">II", head[16:24])


def browser():
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        p = shutil.which(name)
        if p:
            return p
    raise RuntimeError("no headless browser found (google-chrome, chromium)")


def make_png(html_path):
    """Screenshot of the sample opened as a file: 900 px wide, full page height."""
    exe = browser()
    base = [exe, "--headless", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1"]
    with tempfile.TemporaryDirectory() as tmp:
        probe = os.path.join(tmp, "probe.html")        # a copy that writes its own height into the page title
        with open(html_path, encoding="utf-8") as f:
            page = f.read()
        page = page.replace("</body>", "<script>document.title='H='+document.documentElement.scrollHeight</script></body>", 1)
        with open(probe, "w", encoding="utf-8") as f:
            f.write(page)
        out = subprocess.run(base + [f"--window-size={WIDTH},2000", "--dump-dom", "file://" + probe],
                             capture_output=True, text=True, timeout=120, check=True).stdout
        m = re.search(r"<title>H=(\d+)</title>", out)
        if not m:
            raise RuntimeError("could not measure the page height")
        height = int(m.group(1))
        shot = os.path.join(tmp, "shot.png")
        subprocess.run(base + [f"--window-size={WIDTH},{height}", "--screenshot=" + shot, "file://" + html_path],
                       capture_output=True, text=True, timeout=120, check=True)
        shutil.copyfile(shot, PNG)
    print("browser:", exe)


def set_img_size(w, h):
    path = os.path.join(SITE, "index.html")
    with open(path, encoding="utf-8") as f:
        s = f.read()
    new, n = re.subn(r'(<img[^>]*src="[^"]*sample-report\.png"[^>]*?)width="\d+" height="\d+"', rf'\1width="{w}" height="{h}"', s)
    if n != 1:
        raise RuntimeError(f"expected one sample <img> with width and height in index.html, found {n}")
    if new != s:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--png", action="store_true", help="make the PNG with a headless browser")
    args = ap.parse_args(argv)
    case, fx, answers, result, html, pdf, preview = build_files()
    nums = golden.numbers(case, fx, answers, result)
    with open(os.path.join(SITE, "sample-report.html"), "w", encoding="utf-8", newline="") as f:
        f.write(html)
    with open(os.path.join(SITE, "sample-report.pdf"), "wb") as f:
        f.write(pdf)
    set_preview(preview)
    if args.png:
        make_png(os.path.join(SITE, "sample-report.html"))
    w, h = png_size(PNG)
    set_img_size(w, h)
    pins = {k: nums[k] for k in ("case", "questions", "answers_total", "answers_blank", "answers_counted", "engines",
                                 "target_hits", "score", "other_businesses", "register")}
    pins.update({"date": golden.DATE, "png_width": w, "png_height": h})
    golden.write_json(PINS, pins)
    print(json.dumps(pins, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
