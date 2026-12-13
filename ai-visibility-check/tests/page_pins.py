"""One page snapshot for every "this switch is off, so the page is byte-identical" test. Not a test module.

`snapshot(state)` serves the site's pages through `server.H` in memory (no socket, no network) with the environment cleared of
every setting, plus the named `env`, and returns {key: {status, sha256, cache_control}} (and the text of /health/full). The file
`tests/fixtures/page_pins.json` is `scripts/record_pins.py` writing that snapshot from the current code with everything unset;
the tests compare a fresh snapshot with it:

  test_monthly_flagoff.py       AVC_MONTHLY unset, its other settings present, with and without AIVIS_MONTHLY_EFFECTIVE: MONTHLY_PATHS
  test_avc_copy_leftovers.py    AVC_TRACK unset (with and without a ref) and on (no or an invalid ref), R2: REF_PATHS; "/assets/app.js" (F1)
  test_accuracy_flagoff.py      AVC_ACCURACY unset or 0: ACCURACY_PATHS, PART3_PATHS, the POSTs and health_text

Regenerate (after a page changes on purpose; read the diff of the JSON before you commit it):
  python3 ai-visibility-check/scripts/record_pins.py
"""
import contextlib
import hashlib
import io
import json
import os
import re
import sys
import tempfile
from unittest import mock

# The repo holds no contact details (public repo); the placeholders are read when site_config is first imported, so they are set here,
# before anything imports it (tests/conftest.py imports this module first; scripts/record_pins.py too): the pages carry them.
os.environ.setdefault("AVC_BUSINESS_ADDRESS", "Test Operator, 1 Example Street, Example City, Country")
os.environ.setdefault("AVC_SUPPORT_EMAIL", "support@example.com")
os.environ.setdefault("AVC_TRUST_CF", "1")      # tests send CF-Connecting-IP to pick an address

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, "..", "engine"), os.path.join(HERE, "..", "site"), HERE):
    sys.path.insert(0, _p)

PINS_PATH = os.path.join(HERE, "fixtures", "page_pins.json")

MONTHLY_PATHS = ["/", "/ai-answers/phoenix-az", "/assets/app.js", "/assets/config.js", "/assets/style.css", "/city", "/faq.html",
                 "/for/plumbers", "/llms.txt", "/more.html", "/privacy.html", "/refunds.html", "/reserve.html", "/robots.txt",
                 "/sitemap.xml", "/terms.html", "/thanks.html"]
REF_PATHS = ["/for/plumbers", "/city", "/city/dentists-austin-tx", "/ai-answers/phoenix-az"]
REF_VARIANTS = ("", "?ref=abc", "?ref=a%22%3E", "?ref=" + "a" * 40)
PART3_PATHS = ["/accuracy.html", "/go/payLinkAccuracy", "/sample-accuracy.html", "/sample-accuracy.pdf", "/assets/accuracy.js",
               "/accuracy", "/assets/no-such-file.js"]
# monthly_settings: the plan's other settings present and memory-mode Gemini, with AVC_MONTHLY itself unset (what the monthly tests run in).
MONTHLY_SETTINGS = {"AIVIS_GEMINI_MODE": "memory", "AIVIS_MONTHLY_PRODUCT": "00000000-0000-4000-8000-0000000000aa",
                    "AIVIS_MONTHLY_LINK": "https://buy.polar.sh/polar_cl_TESTONLYmonthlyLink0001", "AIVIS_MONTHLY_PLAN_CAP_USD": "30"}
STATES = {"unset": {}, "track_on": {"AVC_TRACK": "1"}, "monthly_settings": MONTHLY_SETTINGS}
INTAKE = {"business": "Maple Leaf Dental", "city": "Austin, TX", "niche": "dentist", "email": "owner@example.test",
          "consent": True, "website": ""}


class _Conn:
    def __init__(self, raw):
        self.inp, self.out = io.BytesIO(raw), io.BytesIO()

    def makefile(self, mode, *a, **k):
        return self.inp if "r" in mode else self.out

    def sendall(self, b):
        self.out.write(b)

    def settimeout(self, t):
        pass

    def setsockopt(self, *a):
        pass


def _http(server, method, path, body=b"", headers=None):
    h = {"Host": "127.0.0.1:1", "Content-Length": str(len(body)), **(headers or {})}
    raw = (f"{method} {path} HTTP/1.1\r\n" + "".join(f"{k}: {v}\r\n" for k, v in h.items()) + "\r\n").encode() + body
    c = _Conn(raw)
    server.H(c, ("127.0.0.1", 1), None)
    head, _, rest = c.out.getvalue().partition(b"\r\n\r\n")
    return int(head.split(b" ", 2)[1]), head.decode("latin-1"), rest


def _norm(b):
    b = re.sub(rb"127\.0\.0\.1(?:%3A|:)\d+", b"HOST", b)
    b = re.sub(rb"ORD-\d{6}-[a-f0-9]{6}", b"ORD", b)
    return re.sub(rb"/status/[A-Za-z0-9_-]{20,}", b"/status/TOKEN", b)


def _entry(status, head, body):
    m = re.search(r"^Cache-Control: (.*)$", head, re.M | re.I)
    return {"status": status, "sha256": hashlib.sha256(_norm(body)).hexdigest(), "cache_control": m.group(1).strip() if m else None}


def get_paths(server, state):
    if state == "track_on":
        return [p + q for p in REF_PATHS for q in REF_VARIANTS]
    if state == "monthly_settings":
        return MONTHLY_PATHS
    accuracy = sorted("/" + n for n in server.PUBLIC_FILES if n not in server.ACCURACY_FILES) + [
        "/", "/health", "/healthz", "/robots.txt", "/sitemap.xml", "/llms.txt", "/assets/config.js", "/assets/style.css",
        "/accuracy.html", "/go/payLinkAccuracy", "/go/payLinkCheck", "/no-such-page", "/api/intake-accuracy", "/for/plumber"]
    ref = [p + q for p in REF_PATHS for q in REF_VARIANTS]
    return sorted(set(accuracy + MONTHLY_PATHS + PART3_PATHS + ref))


def snapshot(state="unset", env=None):
    """{"GET /path": {...}, "POST /api/intake": {...}, ..., "health_text": "..."} for one state (see STATES), with `env` added.
    POSTs and health_text are taken in the "unset" state only."""
    import server
    import track
    with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {**STATES[state], **(env or {})}, clear=True), \
            mock.patch.object(server, "LOCAL_ORDERS", os.path.join(tmp, "orders")), \
            mock.patch.object(track, "data_dir", lambda: tmp):
        track.reset()
        out = {}
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):    # page-view and alert lines
            for p in get_paths(server, state):
                out["GET " + p] = _entry(*_http(server, "GET", p))
            if state == "unset":
                out["POST /api/intake-accuracy"] = _entry(*_http(server, "POST", "/api/intake-accuracy", b"{}",
                                                                 {"Content-Type": "application/json"}))
                out["POST /api/intake"] = _entry(*_http(server, "POST", "/api/intake", json.dumps(INTAKE).encode(),
                                                        {"Content-Type": "application/json"}))
                out["POST /api/intake bad"] = _entry(*_http(server, "POST", "/api/intake", b"{}",
                                                            {"Content-Type": "application/json"}))
                out["health_text"] = _http(server, "GET", "/health/full")[2].decode()
        track.reset()
        return out


def pins():
    with open(PINS_PATH, encoding="utf-8") as f:
        return json.load(f)["states"]
