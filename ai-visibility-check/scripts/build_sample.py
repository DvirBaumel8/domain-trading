#!/usr/bin/env python3
"""Build the public sample report from the 18 Dec 2026 paid-settings run (CR-avc-redesign-analytics-v1 Part B), $0, no network.

  python3 ai-visibility-check/scripts/build_sample.py [--png]

Inputs (engine/tests/fixtures/sample-2026-12-18/): the run's stored answers.json and order-log.json and the NPI register
snapshot that run used. The answers are replayed through the real paid order path (aivis.order.run_order, live
settings: AIVIS_ROUNDS=adaptive, AIVIS_PROMPTS=24, AIVIS_GEMINI_MODE=memory); every answer is stored, so no provider
is called and nothing is spent (the script stops if the replay would make a call).
Writes site/sample-report.html, site/sample-report.pdf, the hero preview in site/index.html (between its markers) and
engine/tests/fixtures/sample-pins.json, and prints the pins. With --png it also makes site/assets/sample-report.png
with a headless Chrome/Chromium (900 px wide, full page height) and sets the <img> size in site/index.html from the
real picture. Without --png the PNG is read as it is. Re-running on unchanged inputs gives byte-identical HTML, PDF and pins.
"""
import argparse
import datetime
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
import golden  # noqa: E402  (puts the engine on the path; numbers() and write_json() are shared)

ROOT = os.path.normpath(os.path.join(HERE, ".."))
SITE = os.path.join(ROOT, "site")
PNG = os.path.join(SITE, "assets", "sample-report.png")
PINS = os.path.join(golden.FIX, "sample-pins.json")
RUN = os.path.join(golden.FIX, "sample-2026-12-18")     # answers.json, order-log.json, register-snapshot.json
CASE = "sample-2026-12-18"
DATE = "2026-12-18"
# The run's order, exactly as Gavriel started it on the VM (DOM-TO-GAVRIEL.md, 18 Dec 2026). Target fixed before the
# run by the written rule: NPI register, active general-dentistry organisations with a Raleigh practice address, lowest NPI.
INTAKE = {"order_id": "SAMPLE-261218", "business_name": "SMITH & TART, DDS, PA", "city": "Raleigh, NC",
          "niche": "dentist", "plan": "check"}
LIVE_ENV = {"AIVIS_ROUNDS": "adaptive", "AIVIS_PROMPTS": "24", "AIVIS_CONFIRM_MAX": "8", "AIVIS_GEMINI_MODE": "memory",
            "AIVIS_ANSWER_POOL_DIR": ""}
LABEL = "A general dental practice in Raleigh, NC"     # the public label; the practice's name never appears
CITY = "Raleigh, NC"
WIDTH = 900
RULE = ("The practice was picked before the run by a fixed rule, not from the answers: in the US NPI registry, the "
        "active general-dentistry practice with a Raleigh practice address and the lowest NPI number.")
RUN_NOTE = ("Real run on 18 Dec 2026 for a real general dental practice in Raleigh, NC (its name is withheld), on that "
            "day's paid-report settings: {q} customer questions, each asked once of ChatGPT, Gemini and Claude ({total} "
            "answers; {blank_words}), then one re-ask round for the questions whose answer named the practice ({reasks} "
            "re-asks on this run). On that run ChatGPT and Claude used live web search and Gemini answered without it, "
            "from the AI model alone. Names were checked against the US NPI registry as read on the run day. " + RULE +
            " Today's paid reports ask ChatGPT and Claude with web search and Gemini from the model's own knowledge, "
            "without web search. A paid report checks ChatGPT, Gemini and Claude and asks {floor} or more questions per "
            "assistant, about your business, so its numbers will differ from this sample.")
REG_WORDING = ("checked against official registers (e.g. the US NPI registry)",
               "checked against official registers where one exists (dentists, orthodontists, chiropractors), e.g. the US NPI registry")
REF_TAG = '<script src="assets/ref.js"></script></body>'
# The home hero's mini report (CR-avc-redesign-analytics-v1 A1, M3): the sample facts, in body-size text, never collapsed.
# The Gemini sentence holds the exact words server.GEMINI_TODAY_MEMORY[0] swaps at serve time when AIVIS_GEMINI_MODE is not memory.
PREVIEW_FACTS = (
    "This is a sample: a real run of 18 Dec 2026 for a dental practice in Raleigh, NC, name withheld. "
    "The practice was picked before the run by a fixed rule, not from the answers.",
    "On that run ChatGPT and Claude used live web search and Gemini answered without it; today's paid reports ask "
    "Gemini from the model's own knowledge, without web search.",
    "Your own report asks about your business, so its numbers will differ from this sample.",
    "{blank} of the {total} answers came back empty and were not counted.",
)
PREVIEW_START, PREVIEW_END = "<!-- sample-preview: made by scripts/build_sample.py -->", "<!-- /sample-preview -->"


def roster():
    from aivis.roster import RosterEntry
    with open(os.path.join(RUN, "register-snapshot.json"), encoding="utf-8") as f:
        snap = json.load(f)
    if snap["count"] != len(snap["entries"]) or not snap["entries"]:
        raise RuntimeError("register snapshot count does not match its entries")
    return [RosterEntry(**{**e, "other_names": tuple(e["other_names"]), "practitioners": tuple(e["practitioners"])})
            for e in snap["entries"]]


def make_result():
    """Replay the stored run through run_order at $0: same settings, same register, no provider call."""
    from aivis.order import Order, run_order
    saved = {k: os.environ.get(k) for k in LIVE_ENV}
    os.environ.update(LIVE_ENV)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, INTAKE["order_id"])
            os.makedirs(folder)
            for name in ("answers.json", "order-log.json"):
                shutil.copyfile(os.path.join(RUN, name), os.path.join(folder, name))
            result, log = run_order(Order(**INTAKE), mode="paid", roster=roster(), out_dir=tmp, unpaid_override=True)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    if log.get("new_calls") or log.get("spent_usd"):
        raise RuntimeError("the replay made a provider call; the sample is built from stored answers only")
    result.score.competitors = sorted(result.score.competitors, key=lambda c: (-c[1], c[0]))   # as golden.py
    with open(os.path.join(RUN, "answers.json"), encoding="utf-8") as f:
        answers = json.load(f)
    return answers, result


def build_files():
    from aivis import report_pdf, report_pro
    answers, result = make_result()
    blank = result.score.blank_answers
    total = result.score.total_answers + blank
    from aivis.config import PROMPTS_RANGE
    note = RUN_NOTE.format(q=len(result.prompts), total=total, reasks=result.run_info["reasks"], floor=PROMPTS_RANGE[0],
                           blank_words=f"{blank} came back empty and are not counted" if blank else "none came back empty")
    html = report_pro.render(result, sample=True, anonymize=True, target_label=LABEL, run_note=note, date=DATE,
                             city_label=CITY)
    if "</body>" not in html:
        raise RuntimeError("renderer output has no </body>")
    # the two page edits the site keeps on its sample: the qualified register claim (test_site_wording) and the ref tag
    if REG_WORDING[0] not in html:
        raise RuntimeError("the renderer's register wording changed; update REG_WORDING")
    html = html.replace(REG_WORDING[0], REG_WORDING[1], 1).replace("</body>", REF_TAG, 1)
    undo = golden._fixed_pdf_date(datetime.datetime(2026, 12, 18, tzinfo=datetime.timezone.utc))
    try:
        pdf = report_pdf.build(result, DATE, "AI Visibility Check", anonymize=True, target_label=LABEL,
                               run_note=note, city_label=CITY)
    finally:
        undo()
    facts = [f.format(blank=blank, total=total) for f in PREVIEW_FACTS if blank or "{blank}" not in f]
    preview = report_pro.preview_card(result, LABEL, CITY, facts)
    return answers, result, html, pdf, preview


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
    answers, result, html, pdf, preview = build_files()
    case = {"id": CASE, "kind": "real-paid-settings", "provenance": "SAMPLE-261218", "niche": INTAKE["niche"]}
    nums = golden.numbers(case, None, answers, result)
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
    pins.update({"date": DATE, "reasks": result.run_info["reasks"], "png_width": w, "png_height": h})
    golden.write_json(PINS, pins)
    print(json.dumps(pins, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
