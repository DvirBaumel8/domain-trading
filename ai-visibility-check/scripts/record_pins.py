#!/usr/bin/env python3
"""Write ai-visibility-check/tests/fixtures/page_pins.json: the one page snapshot (see tests/page_pins.py) recorded from the
CURRENT code with every switch unset (and, for the R2 ref pages, AVC_TRACK on). Run it only after a page changed on purpose,
then read the diff of the JSON: every changed hash is a changed page.

  python3 ai-visibility-check/scripts/record_pins.py            # rewrite the file
  python3 ai-visibility-check/scripts/record_pins.py --check    # exit 1 if the file is not what the code gives now
"""
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "tests"))

import page_pins  # noqa: E402

ABOUT = ("The one page snapshot: sha256 of every page's body (loopback port, order id and status token masked), its status and "
         "Cache-Control, served by server.H in memory with every setting unset (state 'unset'; 'track_on' = AVC_TRACK=1 only; 'monthly_settings' = the monthly plan's other settings and memory-mode Gemini, AVC_MONTHLY unset). "
         "Written by ai-visibility-check/scripts/record_pins.py; read by test_monthly_flagoff.py, test_avc_copy_leftovers.py "
         "and test_accuracy_flagoff.py (see tests/page_pins.py for which pages each covers).")


def build():
    return {"about": ABOUT, "states": {s: page_pins.snapshot(s) for s in page_pins.STATES}}


def main(argv):
    data = json.dumps(build(), indent=1, sort_keys=True) + "\n"
    if "--check" in argv:
        with open(page_pins.PINS_PATH, encoding="utf-8") as f:
            same = f.read() == data
        print("page pins: up to date" if same else "page pins: DIFFERENT from the code (run record_pins.py)")
        return 0 if same else 1
    with open(page_pins.PINS_PATH, "w", encoding="utf-8") as f:
        f.write(data)
    print("wrote", os.path.relpath(page_pins.PINS_PATH))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
