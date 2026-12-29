"""Printer proofs before going live: python3 proof.py [folder]. Needs LOB_TEST_KEY (test_...): Lob then renders a PDF and never prints, posts or charges.
Made-up letters only. Saves one PDF for each sample and prints one line for each; never prints the key."""
import os, sys, time, urllib.request

from fpdf import FPDF

import letter
import vendors

ADDRESSES = {"from_name": "Dana Example", "from_line1": "210 King St", "from_line2": "", "from_city": "San Francisco", "from_state": "CA", "from_zip": "94107",
             "to_name": "Example Company", "to_line1": "475 Lenfant Plz SW", "to_line2": "", "to_city": "Washington", "to_state": "DC", "to_zip": "20260"}
WORDS = "This is a proof.\n\nIt shows where our words land on the page. " + "One more line of text to fill the page. " * 12


def own_file(pages):
    """Text close to every edge, in fonts that are not inside the file: what a customer's form may look like."""
    doc = FPDF(unit="in", format="Letter")
    doc.set_auto_page_break(False)
    for n in range(1, pages + 1):
        doc.add_page()
        for font, y in (("Helvetica", 0.4), ("Times", 3), ("Courier", 6), ("Helvetica", 10.6)):
            doc.set_font(font, size=11)
            doc.text(0.4, y, f"{font}, page {n} of {pages}, {y} inches from the top, 0.4 from the left")
            doc.text(6.6, y, "near the right edge")
    return bytes(doc.output())


SAMPLES = (("words-regular", "any", "first_class", 0), ("words-certified", "any", "certified", 0), ("file-1-page-regular", "upload", "first_class", 1),
           ("file-3-pages-certified", "upload", "certified", 3), ("file-9-pages-return-receipt", "upload", "certified_receipt", 9))


def fetch(url):
    if not url.startswith("https://"):
        raise SystemExit("the proof address is not https")
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read()


def run(key, send=vendors.http, get=fetch, folder="."):
    if not key.startswith("test_"):
        raise SystemExit("LOB_TEST_KEY is needed, and it starts with test_")
    lines = []
    for name, kind, service, pages in SAMPLES:
        answer = {}

        def keep(*args, answer=answer):
            status, d = send(*args)
            answer.update(d, http=status)
            return status, d
        values = {**ADDRESSES, "body": WORDS, "pages": pages}
        pdf = own_file(pages) if pages else letter.FPDFLetter(kind, values, letter.datetime.datetime.now()).bytes
        try:
            vendors.Lob(key, keep).post({"id": f"proof-{name}-{int(time.time())}", "kind": kind, "service": service, "values": values}, pdf)
        except (vendors.Refused, vendors.Unclear) as e:
            lines.append(f"{name}: {e}. {(answer.get('error') or {}).get('message', '')}")
            continue
        url = answer.get("url", "")
        for wait in (0, 3, 6, 12):          # the PDF is ready a few seconds after the answer
            time.sleep(wait)
            try:
                proof = get(url)
                break
            except OSError:
                proof = b""
        if proof:
            with open(os.path.join(folder, name + ".pdf"), "wb") as f:
                f.write(proof)
        lines.append(f"{name}: {'saved' if proof else 'accepted, the PDF did not open'}, {answer['id']}")
    return lines


if __name__ == "__main__":
    print("\n".join(run(os.environ.get("LOB_TEST_KEY", ""), folder=sys.argv[1] if len(sys.argv) > 1 else ".")))
