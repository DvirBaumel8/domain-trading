"""R1 accuracy audit, parts 2 and 3: with AVC_ACCURACY unset (and with 0) every static page, every generated page, /health, the 404
of /api/intake-accuracy, /accuracy.html and the new part-3 paths, and a base order's /api/intake equal the page pin: state "unset" of
tests/fixtures/page_pins.json, the one page snapshot (tests/page_pins.py serves it, scripts/record_pins.py writes it from the current
code with every setting unset). Pages covered here: every key of that state except the R2 ref variants and the monthly-only
repeats, i.e. all of server.PUBLIC_FILES (not the R1 files), "/", /health, /healthz, /robots.txt, /sitemap.xml, /llms.txt,
/assets/config.js, /assets/style.css, /go/payLinkCheck, /no-such-page, /for/plumber, the R1 paths (/accuracy.html, /accuracy,
/go/payLinkAccuracy, /sample-accuracy.html and .pdf, /assets/accuracy.js, an unknown asset), /api/intake-accuracy, the two
/api/intake POSTs and health_text (the operator view /health/full)."""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import page_pins  # noqa: E402
from test_accuracy_intake import AccBase, http  # noqa: E402

PID = "00000000-0000-4000-8000-0000000000a1"
R1_ENV = {"AIVIS_ACCURACY_PRODUCT": PID, "AIVIS_ACCURACY_CAP_USD": "2.5"}
PINNED = page_pins.pins()["unset"]
# the keys the R1 flag-off test covers: everything in the state, but the R2 ref variants (they belong to the copy test)
KEYS = sorted(k for k in PINNED if "?ref=" not in k)


def snapshot(flag=None, extra=None):
    env = {**({} if flag is None else {"AVC_ACCURACY": flag}), **(extra or {})}
    return page_pins.snapshot("unset", env)


class FlagUnset(AccBase):
    flag = None

    def setUp(self):
        super().setUp()
        for k in ("AIVIS_ACCURACY_PRODUCT", "AIVIS_ACCURACY_CAP_USD", "AIVIS_AUTORUN", "AIVIS_ALLOW_PAID", "OPENAI_API_KEY",
                  "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "ORDER_ALERT_WEBHOOK_URL", "POLAR_WEBHOOK_SECRET"):
            os.environ.pop(k, None)          # the environment the pins were recorded in: nothing set

    def test_every_page_route_and_health_equal_the_pin(self):
        got = snapshot(self.flag)
        self.assertEqual(sorted(k for k in got if "?ref=" not in k), KEYS)
        for k in KEYS:
            self.assertEqual(got[k], PINNED[k], k)

    def test_health_has_no_accuracy_key(self):
        body = json.loads(http("GET", "/health/full")[2])
        self.assertNotIn("accuracy", body)

    def test_the_sample_and_asset_paths_are_unknown_paths(self):
        unknown = http("GET", "/no-such-page")
        for path in ("/accuracy.html", "/sample-accuracy.html", "/sample-accuracy.pdf", "/assets/accuracy.js", "/go/payLinkAccuracy"):
            self.assertEqual(http("GET", path)[0::2], unknown[0::2], path)

    def test_everything_else_set_does_not_turn_anything_on(self):
        """The product id, the checkout link and the cap set, the flag still off: the pins hold and /go/ is 404."""
        os.environ.update({**R1_ENV, "AIVIS_ACCURACY_LINK": "https://buy.polar.sh/polar_cl_TESTONLYaccuracyLink01"})
        for k, v in snapshot(self.flag, {**R1_ENV, "AIVIS_ACCURACY_LINK": "https://buy.polar.sh/polar_cl_TESTONLYaccuracyLink01"}).items():
            if k in ("POST /api/intake", "POST /api/intake bad") or "?ref=" in k:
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
    """A sanity check on the pins themselves: with the flag on, only /health, the R1 routes and pages, and the three legal
    pages differ."""

    def test_only_health_and_the_new_route_differ(self):
        got = snapshot("1", R1_ENV)
        diff = sorted(k for k in KEYS if got[k] != PINNED[k])
        self.assertIn("health_text", diff)
        self.assertIn("POST /api/intake-accuracy", diff)
        for k in diff:
            self.assertIn(k, ("health_text", "GET /health", "GET /healthz", "POST /api/intake-accuracy",
                              "POST /api/intake", "POST /api/intake bad",
                              # part 3: with the flag on, the page is served and the three legal pages carry the R1 wording
                              "GET /accuracy.html", "GET /refunds.html", "GET /terms.html", "GET /privacy.html",
                              "GET /sample-accuracy.html", "GET /sample-accuracy.pdf", "GET /assets/accuracy.js"), k)


if __name__ == "__main__":
    unittest.main()
