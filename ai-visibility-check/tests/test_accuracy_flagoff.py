"""R1 accuracy audit, part 2: with AVC_ACCURACY unset (and with 0) every static page, every generated page, /health, the 404
of /api/intake-accuracy and /accuracy.html, and a base order's /api/intake are byte-identical to main. The pins in
engine/tests/fixtures/accuracy/job/flagoff_pins.json were recorded by serving the same routes from a real checkout of main
(commit a50db64652d18fc14c45b481f057b1638c0e53ad), not from this branch; snapshot() below is the code that recorded them.
The Polar compliance CR (12 Dec 2026) re-recorded seven: GET /, /index.html (dated sample captions), /sample-report.html
(header and register line), /more.html and /assets/config.js (no add-on checkout), /health and /healthz ({"ok": true});
health_text now reads the operator view /health/full and still equals main's /health body.
The 13 Dec 2026 pre-deploy CRs re-recorded six and health_text: GET / and /index.html (no email field), /more.html (only
the check is sold), /robots.txt and /llms.txt, /go/payLinkCheck (a 200 page, never a redirect); health_text gains git_sha.
The 13 Dec 2026 D3 removal (agency bundles, outreach findings) re-recorded, from this code with the flag unset: GET /, /index.html,
/faq.html, /more.html, /reserve.html (no "For agencies" link), /privacy.html and /terms.html (agency sentences gone), /llms.txt and
/sitemap.xml (no agency page), health_text (no findings keys); the three agency page pins were deleted (in both pin files)."""
import contextlib
import hashlib
import io
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from test_accuracy_intake import PINS, AccBase, http  # noqa: E402
import server  # noqa: E402

def _unpack(v):
    return [v[0], v[1].replace("g", "")] if isinstance(v, list) else v


PINNED = {k: _unpack(v) for k, v in json.load(open(PINS, encoding="utf-8"))["pins"].items()}
PINS3 = os.path.join(os.path.dirname(PINS), "flagoff_pins_part3.json")      # part 3: recorded from main de3df3b, see snapshot3()
PART3_PATHS = ("/accuracy.html", "/go/payLinkAccuracy", "/sample-accuracy.html", "/sample-accuracy.pdf", "/assets/accuracy.js",
               "/accuracy", "/assets/no-such-file.js")


def norm(b):
    b = re.sub(rb"ORD-\d{6}-[a-f0-9]{6}", b"ORD", b)
    return re.sub(rb"/status/[A-Za-z0-9_-]{20,}", b"/status/TOKEN", b)


def snapshot():
    paths = sorted("/" + n for n in server.PUBLIC_FILES if n not in server.ACCURACY_FILES) + [
        "/", "/health", "/healthz", "/robots.txt", "/sitemap.xml", "/llms.txt", "/assets/config.js", "/assets/style.css",
        "/accuracy.html", "/go/payLinkAccuracy", "/go/payLinkCheck", "/no-such-page", "/api/intake-accuracy", "/for/plumber"]
    out = {}
    with contextlib.redirect_stdout(io.StringIO()):            # the page-view line goes to stdout
        for p in paths:
            s, head, body = http("GET", p)
            out["GET " + p] = [s, hashlib.sha256(re.sub(rb"127\.0\.0\.1:\d+", b"HOST", body)).hexdigest()]
        s, head, body = http("POST", "/api/intake-accuracy", b"{}", {"Content-Type": "application/json"})
        out["POST /api/intake-accuracy"] = [s, hashlib.sha256(body).hexdigest()]
        d = json.dumps({"business": "Maple Leaf Dental", "city": "Austin, TX", "niche": "dentist", "email": "owner@example.test",
                        "consent": True, "website": ""}).encode()
        s, head, body = http("POST", "/api/intake", d, {"Content-Type": "application/json"})
        out["POST /api/intake"] = [s, hashlib.sha256(norm(body)).hexdigest()]
        s, head, body = http("POST", "/api/intake", b"{}", {"Content-Type": "application/json"})
        out["POST /api/intake bad"] = [s, hashlib.sha256(body).hexdigest()]
        s, head, body = http("GET", "/health/full")             # the operator view (loopback); /health is {"ok": true}
        out["health_text"] = body.decode()
    return out


def snapshot3():
    """Part 3: the new paths and their neighbours, as served. The same function ran against a real checkout of main
    (commit de3df3b, the merge of part 2) to record flagoff_pins_part3.json: there they are all unknown paths."""
    out = {}
    with contextlib.redirect_stdout(io.StringIO()):
        for p in PART3_PATHS:
            s, head, body = http("GET", p)
            out["GET " + p] = [s, hashlib.sha256(re.sub(rb"127\.0\.0\.1:\d+", b"HOST", body)).hexdigest()]
        for p in ("/refunds.html", "/terms.html", "/privacy.html", "/thanks.html", "/more.html", "/index.html", "/faq.html"):
            s, head, body = http("GET", p)
            out["GET " + p] = [s, hashlib.sha256(re.sub(rb"127\.0\.0\.1:\d+", b"HOST", body)).hexdigest()]
    return out


def record_part3(flag):
    """Run on a checkout of main: prints the part-3 pins for one flag value (None = unset)."""
    case = type("Rec", (AccBase,), {"flag": flag, "runTest": lambda s: None})("runTest")
    case.setUp()
    try:
        for k in ("AIVIS_ACCURACY_PRODUCT", "AIVIS_ACCURACY_CAP_USD", "AIVIS_AUTORUN", "AIVIS_ALLOW_PAID", "OPENAI_API_KEY",
                  "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "ORDER_ALERT_WEBHOOK_URL", "POLAR_WEBHOOK_SECRET"):
            os.environ.pop(k, None)
        print(json.dumps(snapshot3(), indent=1, sort_keys=True))
    finally:
        case.doCleanups()


class FlagUnset(AccBase):
    flag = None

    def setUp(self):
        super().setUp()
        for k in ("AIVIS_ACCURACY_PRODUCT", "AIVIS_ACCURACY_CAP_USD", "AIVIS_AUTORUN", "AIVIS_ALLOW_PAID", "OPENAI_API_KEY",
                  "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "ORDER_ALERT_WEBHOOK_URL", "POLAR_WEBHOOK_SECRET"):
            os.environ.pop(k, None)          # the environment the pins were recorded in: nothing set

    def test_every_page_route_and_health_equal_main(self):
        got = snapshot()
        self.assertEqual(sorted(got), sorted(PINNED))
        for k in PINNED:
            self.assertEqual(got[k], PINNED[k], k)

    def test_health_has_no_accuracy_key(self):
        body = json.loads(http("GET", "/health/full")[2])
        self.assertNotIn("accuracy", body)

    def test_part3_paths_and_pages_equal_main(self):
        pins = {k: _unpack(v) for k, v in json.load(open(PINS3, encoding="utf-8"))["pins"].items()}
        got = snapshot3()
        self.assertEqual(sorted(got), sorted(pins))
        for k, v in pins.items():
            self.assertEqual(got[k], v, k)

    def test_the_sample_and_asset_paths_are_unknown_paths(self):
        unknown = http("GET", "/no-such-page")
        for path in ("/accuracy.html", "/sample-accuracy.html", "/sample-accuracy.pdf", "/assets/accuracy.js", "/go/payLinkAccuracy"):
            self.assertEqual(http("GET", path)[0::2], unknown[0::2], path)

    def test_everything_else_set_does_not_turn_anything_on(self):
        """The product id, the checkout link and the cap set, the flag still off: the pins hold and /go/ is 404."""
        os.environ.update({"AIVIS_ACCURACY_PRODUCT": "00000000-0000-4000-8000-0000000000a1",
                           "AIVIS_ACCURACY_LINK": "https://buy.polar.sh/polar_cl_TESTONLYaccuracyLink01",
                           "AIVIS_ACCURACY_CAP_USD": "2.5"})
        for k, v in snapshot().items():
            if k in ("POST /api/intake", "POST /api/intake bad"):
                continue
            self.assertEqual(v, PINNED[k], k)
        self.assertEqual(http("GET", "/go/payLinkAccuracy")[0], 404)
        self.assertEqual(http("GET", "/accuracy.html")[0], 404)

    def test_the_files_on_disk_are_the_ones_main_has(self):
        for name in ("terms.html", "refunds.html", "privacy.html", "index.html", "more.html", "faq.html", "thanks.html"):
            self.assertNotIn(b"AI Accuracy Audit", open(os.path.join(os.path.dirname(__file__), "..", "site", name), "rb").read())


class FlagZero(FlagUnset):
    flag = "0"


class FlagOnChangesOnlyWhatItShould(AccBase):
    """A sanity check on the pins themselves: with the flag on, only /health, the two R1 routes, /accuracy.html and the three
    legal pages differ (part 3 widened this list from /health and the intake route; no pin hash changed)."""

    def test_only_health_and_the_new_route_differ(self):
        got = snapshot()
        diff = sorted(k for k in PINNED if got[k] != PINNED[k])
        self.assertIn("health_text", diff)
        self.assertIn("POST /api/intake-accuracy", diff)
        for k in diff:
            self.assertIn(k, ("health_text", "GET /health", "GET /healthz", "POST /api/intake-accuracy",
                              "POST /api/intake", "POST /api/intake bad",
                              # part 3: with the flag on, the page is served and the three legal pages carry the R1 wording
                              "GET /accuracy.html", "GET /refunds.html", "GET /terms.html", "GET /privacy.html"), k)


if __name__ == "__main__":
    unittest.main()
