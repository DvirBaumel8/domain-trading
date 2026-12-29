"""The customer's own PDF: taking it out of the form, and checking that we can print it. The file itself is never changed."""
import json, os, re, subprocess, sys, threading

MAX_FILE = 5_000_000        # Lob: "File size under 5MB"
ONE_SIDED, MAX_PAGES = 4, 9     # with the address page and the Certified Mail sheet, both stay inside 6 sheets, where the envelope and price change
SECONDS, MEMORY = 10, 512 * 2 ** 20
_BUSY = threading.BoundedSemaphore(2)      # two files are opened at a time; the others wait their turn
_BOUNDARY = re.compile(r'boundary="?([^";,]{1,70})"?', re.I)
_NAME = re.compile(rb'\bname="([^"]*)"', re.I)


def parts(content_type, body):
    """{field: bytes} of a multipart form. A damaged form gives what was readable; missing fields are named to the customer later."""
    m = _BOUNDARY.search(content_type)
    out = {}
    if not m:
        return out
    for piece in (b"\r\n" + body).split(b"\r\n--" + m[1].encode())[1:]:
        head, gap, value = piece.partition(b"\r\n\r\n")
        name = _NAME.search(head)
        if gap and name:
            out.setdefault(name[1].decode("utf-8", "replace"), value)
    return out


def check(pdf):
    """(pages, problem). The file comes from a stranger, so it is opened in a separate process with a time and memory limit."""
    if not pdf:
        return 0, "Please choose your PDF file."
    if len(pdf) > MAX_FILE:
        return 0, "The file can be up to 5 MB."
    if b"%PDF-" not in pdf[:1024]:
        return 0, "This is not a PDF. Save the document as a PDF and choose it again."
    try:
        with _BUSY:
            run = subprocess.run([sys.executable, os.path.abspath(__file__)], input=pdf, capture_output=True, timeout=SECONDS, env={"PATH": os.environ.get("PATH", "")})
        answer = json.loads(run.stdout) if run.returncode == 0 else {}
    except (subprocess.TimeoutExpired, ValueError):
        answer = {}
    pages, problem = answer.get("pages", 0), answer.get("problem", "unreadable")
    return pages, {
        "": "",
        "locked": "The file has a password. Save a copy without one and choose it again.",
        "size": "Every page must be US Letter size, upright (8.5 x 11 in). Print the document to PDF with paper size Letter and choose it again.",
        "pages": f"The file can have up to {MAX_PAGES} pages.",
    }.get(problem, "We could not open this file. Print the document to PDF and choose it again.")


def _look(data):
    import io
    from pypdf import PdfReader
    r = PdfReader(io.BytesIO(data))
    if r.is_encrypted:
        return {"problem": "locked"}
    n = len(r.pages)
    if not 0 < n <= MAX_PAGES:
        return {"pages": n, "problem": "pages" if n else "unreadable"}
    for p in r.pages:
        box, unit = p.cropbox, float(p.get("/UserUnit", 1))
        w, h = abs(float(box.width)) * unit, abs(float(box.height)) * unit
        if p.rotation % 180:
            w, h = h, w
        if abs(w - 612) > 4 or abs(h - 792) > 4:
            return {"pages": n, "problem": "size"}
        contents = p.get_contents()
        if contents is None and "/Annots" not in p and n == 1:
            return {"pages": n, "problem": "unreadable"}
    return {"pages": n, "problem": ""}


if __name__ == "__main__":
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY, MEMORY))
    resource.setrlimit(resource.RLIMIT_CPU, (SECONDS, SECONDS))
    print(json.dumps(_look(sys.stdin.buffer.read())))
