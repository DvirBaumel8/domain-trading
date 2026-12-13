"""The one page snapshot (fixtures/page_pins.json): it is what scripts/record_pins.py writes from the code, and it notices a changed page."""
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

import page_pins
import server

HERE = os.path.dirname(os.path.abspath(__file__))
RECORD = os.path.join(HERE, "..", "scripts", "record_pins.py")


class PagePins(unittest.TestCase):
    def test_the_file_is_what_the_recorder_writes_now(self):
        """Fails when a page changed on purpose and the file was not regenerated: run scripts/record_pins.py and read the diff."""
        out = subprocess.run([sys.executable, RECORD, "--check"], capture_output=True, text=True, timeout=120)
        self.assertEqual((out.returncode, out.stdout.strip()), (0, "page pins: up to date"), out.stdout + out.stderr)

    def test_the_states_and_what_each_covers(self):
        pins = page_pins.pins()
        self.assertEqual(sorted(pins), ["monthly_settings", "track_on", "unset"])
        self.assertEqual(sorted(pins["monthly_settings"]), sorted("GET " + p for p in page_pins.MONTHLY_PATHS))
        self.assertEqual(len(pins["track_on"]), len(page_pins.REF_PATHS) * len(page_pins.REF_VARIANTS))
        for path in page_pins.PART3_PATHS + page_pins.MONTHLY_PATHS + page_pins.REF_PATHS:
            self.assertIn("GET " + path, pins["unset"], path)
        for k in ("POST /api/intake", "POST /api/intake bad", "POST /api/intake-accuracy", "health_text"):
            self.assertIn(k, pins["unset"], k)

    def test_a_changed_page_changes_the_snapshot(self):
        real = server.render_page
        with mock.patch.object(server, "render_page", lambda raw, *a, **k: real(raw, *a, **k) + b"<!-- changed -->"):
            got = page_pins.snapshot("monthly_settings")
        pin = page_pins.pins()["monthly_settings"]
        self.assertIn("GET /faq.html", [k for k in pin if got[k] != pin[k]])

    def test_the_snapshot_is_the_same_twice(self):
        self.assertEqual(page_pins.snapshot("monthly_settings"), page_pins.snapshot("monthly_settings"))

    def test_no_port_order_id_or_token_is_in_the_file(self):
        text = open(page_pins.PINS_PATH, encoding="utf-8").read()
        self.assertNotRegex(text, r"ORD-\d{6}-[a-f0-9]{6}")
        json.loads(text)


if __name__ == "__main__":
    unittest.main()
