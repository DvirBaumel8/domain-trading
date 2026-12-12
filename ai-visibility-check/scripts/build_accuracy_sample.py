#!/usr/bin/env python3
"""Build the public sample of the R1 AI Accuracy Audit (CR-R1-ACCURACY part 3), $0 and offline.

  python3 ai-visibility-check/scripts/build_accuracy_sample.py [--out DIR]

Writes sample-accuracy.html and sample-accuracy.pdf (default folder: site/) from a synthetic fixture: a made-up business with
the reserved numbers 555-0100 to 555-0199 and example.com / example.test addresses, scripted answers (no provider, no key, no
network), every cell type, the Gemini column and a "Where to correct it" list. The same code that renders a real report renders
it; SAMPLE is stamped on the page and on every page of the PDF. Re-running gives byte-identical files.
"""
import argparse
import json
import os
import socket
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "engine"))

from aivis.accuracy import job as ajob          # noqa: E402
from aivis.accuracy import report, report_pdf   # noqa: E402
from aivis.accuracy import score as S           # noqa: E402
from aivis.accuracy.facts import validate_facts  # noqa: E402
from aivis.accuracy.scripted import ScriptedAccuracyProvider  # noqa: E402

SITE = os.path.join(ROOT, "site")
ORDER_ID = "ORD-SAMPLE-001"
ASKED_AT = "2026-12-12T11:18:00+02:00"
SAMPLE_NOTE = ("SAMPLE. This report was made from invented data for a made-up business. It shows the layout of a real "
               "report. No real business, phone number or website is shown.")
FACTS = {
    "business_name": "Sample Dental Studio", "city": "Austin, TX", "niche": "dentist", "street": "123 Main Street",
    "zip": "78701", "phone": "(512) 555-0142", "website": "https://www.example.com", "email": "owner@example.test",
    "services": ["teeth cleaning", "dental implants", "teeth whitening"], "consent": True,
    "hours": [["09:00", "17:00"]] * 5 + [["10:00", "14:00"], "closed"],
}
PROSE = {"q1": "You can reach Sample Dental Studio on the number below, and it is on Main Street in Austin.",
         "q2": "Sample Dental Studio keeps regular weekday hours, with a shorter Saturday.",
         "q3": "Sample Dental Studio is normally open on that day.",
         "q4": "Sample Dental Studio has a website and offers general dental services."}
HEAD = "FACTS\nbusiness: Sample Dental Studio\ncity: Austin, TX\n"
HOURS_OK = ("hours_mon: 9:00 AM - 5:00 PM\nhours_tue: 9:00 AM - 5:00 PM\nhours_wed: 9:00 AM - 5:00 PM\n"
            "hours_thu: 9:00 AM - 5:00 PM\nhours_fri: 9:00 AM - 5:00 PM\nhours_sat: 10:00 AM - 2:00 PM\nhours_sun: Closed")
SITE_Q4 = "website: https://www.example.com\nservices_offered: teeth cleaning, dental implants, teeth whitening"
CITES = ["https://www.example.com/contact", "https://directory.example.test/sample-dental-studio"]


def _block(q, body):
    return PROSE[q] + "\n" + HEAD + body


def _script(phone, address, hours, q4, q3="open_thu: yes\nhours_thu: 9:00 AM - 5:00 PM"):
    return {"q1": _block("q1", f"phone: {phone}\naddress: {address}"), "q2": _block("q2", hours), "q3": _block("q3", q3),
            "q4": _block("q4", q4)}


def providers():
    right = "123 Main St, Austin, TX 78701"
    chatgpt = _script("(512) 555-0142", right, HOURS_OK.replace("hours_tue: 9:00 AM", "hours_tue: 8:00 AM"), SITE_Q4)
    chatgpt["q1"] = (_block("q1", "phone: (512) 555-0199\naddress: " + right),) * 2        # a different number, asked twice
    chatgpt["q2"] = (_block("q2", HOURS_OK.replace("hours_tue: 9:00 AM", "hours_tue: 8:00 AM")),) * 2
    claude = _script("(512) 555-0142", right, HOURS_OK.replace("hours_sat: 10:00 AM - 2:00 PM", "hours_sat: by appointment"),
                     "website: https://www.example.com\nservices_offered: none")
    gemini = _script("(512) 555-0142", "456 Oak Avenue, Austin, TX", HOURS_OK, SITE_Q4)
    cites = {"q1": CITES, "q2": CITES[:1], "q3": CITES[:1], "q4": CITES[:1]}
    return {"openai": ScriptedAccuracyProvider("openai", chatgpt, cites),
            "claude": ScriptedAccuracyProvider("claude", claude, cites),
            "gemini": ScriptedAccuracyProvider("gemini", gemini)}


def evaluation():
    return S.evaluate(validate_facts(FACTS), ORDER_ID, providers(), ASKED_AT)


def build_files():
    """-> (html str, pdf bytes, accuracy dict). Pure: no clock, no network."""
    ev = evaluation()
    accuracy = json.loads(json.dumps(ajob.structured(ev, ORDER_ID, None)))
    html = report.render(ev)
    note = f'<p class="notice" style="border:2px solid #b00000;padding:10px"><b>{report.esc(SAMPLE_NOTE)}</b></p>'
    html = html.replace('<div class="wrap" style="max-width:960px">', '<div class="wrap" style="max-width:960px">' + note, 1)
    html = html.replace(f"<title>{report.esc(report.texts.ACCURACY_NAME)}</title>",
                        f"<title>SAMPLE - {report.esc(report.texts.ACCURACY_NAME)}</title>", 1)
    html = html.replace("<h1>", "<h1>SAMPLE: ", 1)
    foot = ('<p><a href="/accuracy.html">Back to the AI Accuracy Audit</a></p></div></section><footer><div class="wrap">'
            '<p>&copy; 2026 Dvir Baumel &middot; <span class="addr">{{BUSINESS_ADDRESS}}</span></p></div></footer></body>')
    html = html.replace("</div></section></body>", foot, 1)
    return html, report_pdf.build(accuracy, stamp="SAMPLE"), accuracy


def build(out=SITE):
    html, pdf, _ = build_files()
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "sample-accuracy.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    with open(os.path.join(out, "sample-accuracy.pdf"), "wb") as f:
        f.write(pdf)
    return html, pdf


def _no_network(*a, **k):
    raise AssertionError("network")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", default=SITE)
    args = ap.parse_args(argv)
    socket.socket.connect = _no_network              # the builder must work offline: any connection attempt is a bug
    socket.create_connection = _no_network
    urllib.request.urlopen = _no_network
    build(args.out)
    print("wrote sample-accuracy.html and sample-accuracy.pdf to", os.path.abspath(args.out))


if __name__ == "__main__":
    main()
