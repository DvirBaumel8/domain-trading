"""The customer's own file: taking it out of the form, and checking that we can print it. A PDF is never changed; photos and a Word file become a PDF first."""
import json, os, re, struct, subprocess, sys, threading, urllib.error, urllib.request

MAX_FILE = 5_000_000        # Lob: "File size under 5MB"
ONE_SIDED, MAX_PAGES = 4, 60    # Lob takes 120 pages on both sides. Over 6 sheets it uses a large flat envelope, $2.495 more (help.lob.com, 31 Dec 2026), and the extra pages pay for it
MAX_PHOTOS = 30
MAX_PHOTO = 10_000_000      # a phone photo; on paper it becomes about 0.4 MB
SECONDS, MEMORY = 20, 512 * 2 ** 20
_BUSY = threading.BoundedSemaphore(2)      # two files are opened at a time; the others wait their turn
_BOUNDARY = re.compile(r'boundary="?([^";,]{1,70})"?', re.I)
_NAME = re.compile(rb'\bname="([^"]*)"', re.I)


def parts(content_type, body):
    """{field: bytes} of a multipart form, and `file`: a list, because several photos may come. A damaged form gives what was readable;
    missing fields are named to the customer later."""
    m = _BOUNDARY.search(content_type)
    out = {}
    if not m:
        return out
    mark = b"--" + m[1].encode()
    at = len(mark) if body.startswith(mark) else -1
    mark = b"\r\n" + mark
    while at >= 0:              # by position, not by split: a 30 MB form is copied once, not four times
        end = body.find(mark, at)
        gap = body.find(b"\r\n\r\n", at, end if end >= 0 else len(body))
        name = _NAME.search(body[at:gap]) if gap >= 0 else None
        value = body[gap + 4:end if end >= 0 else len(body)] if name else b""
        at = end + len(mark) if end >= 0 else -1
        if name:
            field = name[1].decode("utf-8", "replace")
            if field == "file":
                out.setdefault(field, []).extend([value] if value else [])
            else:
                out.setdefault(field, value)
    return out


def flat(pages, certified):
    """More than 6 sheets, so not folded: the file, the address page in front, and the sheet that Certified Mail adds."""
    return pages > ONE_SIDED and pages // 2 + 1 + bool(certified) > 6


def _photo(data):
    return data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n"


def prepare(files, convert_url=""):
    """(pdf, pages, made, problem): one PDF we can print, from a PDF, photos or a Word file. `made`: what we turned into a PDF."""
    if not files:
        return b"", 0, "", "Please choose your file."
    pdf, made = files[0], ""
    if all(_photo(f) for f in files):
        if len(files) > MAX_PHOTOS:
            return b"", 0, "", f"You can send up to {MAX_PHOTOS} photos."
        if any(len(f) > MAX_PHOTO for f in files):
            return b"", 0, "", "Each photo can be up to 10 MB."
        pdf, made = _run("photos", b"".join(struct.pack(">I", len(f)) + f for f in files)), "photos"
        if not pdf:
            return b"", 0, "", "We could not open a photo. Please take it again, or save it as JPG."
    elif len(files) > 1:
        return b"", 0, "", "Please choose one file, or only photos."
    elif pdf[:4] == b"PK\x03\x04" and b"word/" in pdf and convert_url:
        if len(pdf) > MAX_FILE:
            return b"", 0, "", "The file can be up to 5 MB."
        pdf, made = _word(pdf, convert_url), "Word file"
        if not pdf:
            return b"", 0, "", "We could not open this Word file. Save it as a PDF and choose it again."
    pages, problem = check(pdf)
    return pdf, pages, made, problem


def _word(docx, url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=docx, method="POST"), timeout=60) as r:
            return r.read()
    except (OSError, ValueError):       # HTTPError is an OSError
        return b""


def _run(job, data):
    """The file comes from a stranger, so it is opened in a separate process with a time and memory limit. b'' when that failed."""
    try:
        with _BUSY:
            run = subprocess.run([sys.executable, os.path.abspath(__file__), job], input=data, capture_output=True, timeout=SECONDS, env={"PATH": os.environ.get("PATH", "")})
        return run.stdout if run.returncode == 0 else b""
    except subprocess.TimeoutExpired:
        return b""


def check(pdf):
    """(pages, problem) of a PDF."""
    if not pdf:
        return 0, "Please choose your file."
    if len(pdf) > MAX_FILE:
        return 0, "The file can be up to 5 MB."
    if b"%PDF-" not in pdf[:1024]:
        return 0, "We cannot read this kind of file. Save the document as a PDF and choose it again."
    answer = json.loads(_run("look", pdf) or b"{}")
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


def _photos(data):
    """One US Letter page per photo, upright, black and white, inside a half-inch margin."""
    import io
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = 60_000_000
    pages, at = [], 0
    count = 0
    while at < len(data):
        at, count = at + 4 + struct.unpack_from(">I", data, at)[0], count + 1
    at, dots = 0, 200 if count <= 10 else 150           # many photos still make one file that the printer takes
    while at < len(data):
        size = struct.unpack_from(">I", data, at)[0]
        photo = Image.open(io.BytesIO(data[at + 4:at + 4 + size]), formats=("JPEG", "PNG"))
        at += 4 + size
        if photo.width * photo.height > Image.MAX_IMAGE_PIXELS:
            raise ValueError("too many pixels")
        photo.draft("L", (2200, 2200))                  # a big JPEG is opened small
        photo = ImageOps.exif_transpose(photo)
        if photo.mode in ("RGBA", "LA", "P"):           # see-through parts are white paper, not black
            photo = photo.convert("RGBA")
            photo = Image.alpha_composite(Image.new("RGBA", photo.size, "white"), photo)
        photo = ImageOps.contain(photo.convert("L"), (int(7.5 * dots), 10 * dots))
        page = Image.new("L", (int(8.5 * dots), 11 * dots), 255)
        page.paste(photo, ((page.width - photo.width) // 2, dots // 2))
        pages.append(page)
    for size, quality in ((dots, 75), (dots, 50), (110, 50), (110, 30)):
        if size < dots:
            pages, dots = [p.resize((p.width * size // dots, p.height * size // dots)) for p in pages], size
        out = io.BytesIO()
        pages[0].save(out, "PDF", resolution=dots, save_all=True, append_images=pages[1:], quality=quality)
        if out.tell() <= MAX_FILE:
            break
    return out.getvalue()


if __name__ == "__main__":
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY, MEMORY))
    resource.setrlimit(resource.RLIMIT_CPU, (SECONDS, SECONDS))
    _in = sys.stdin.buffer.read()
    sys.stdout.buffer.write(_photos(_in) if sys.argv[1] == "photos" else json.dumps(_look(_in)).encode())
