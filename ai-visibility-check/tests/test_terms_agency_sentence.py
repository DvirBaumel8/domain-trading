"""The terms' pack sentence (CR-avc-agency-page-only-on-sale-2026-12-14): the file keeps the flag-off sentence (no resale); with
AIVIS_AGENCY=1 the served terms say what an Agency Report Pack buyer may do, and the privacy notice adds the agency-sharing
sentence. Served in memory, offline."""
import os
import pathlib
import re
import unittest
from unittest import mock

import page_pins  # noqa: F401  (paths and the placeholder contact env)
import agency_web
import server
from onsale import http

TERMS = pathlib.Path(__file__).resolve().parent.parent / "site" / "terms.html"
OLD = "separate agency agreement"
NEW = ("If you bought an Agency Report Pack, you may deliver each report to the one client business "
       "it was made for, under your own brand. You may not resell, sublicense or redistribute reports "
       "otherwise, or offer them as a standalone product to third parties.")
OFF = "The report we deliver is for you to use in your business. You may not resell, sublicense or redistribute reports"
SHARE = "We may also share a report with an agency that ordered it for you, if you are their client."


def served(path, on):
    env = {k: v for k, v in os.environ.items() if not k.startswith("AIVIS_AGENCY")}
    if on:
        env["AIVIS_AGENCY"] = "1"
    with mock.patch.dict(os.environ, env, clear=True):
        st, _, body = http(server, "GET", path)
    return st, re.sub(r"\s+", " ", body.decode())


class TermsAgencySentence(unittest.TestCase):
    def test_the_file_holds_the_flag_off_sentence(self):
        text = TERMS.read_text(encoding="utf-8")
        self.assertEqual(text.count(OFF), 1)
        self.assertNotIn(NEW, text)
        self.assertNotIn(OLD, text)
        self.assertEqual(text.encode().count(agency_web.TERMS_OFF), 1)        # the swap has exactly one anchor

    def test_flag_on_the_pack_sentence_once(self):
        st, page = served("/terms.html", True)
        self.assertEqual((st, page.count(NEW)), (200, 1))
        self.assertNotIn(OFF, page)
        self.assertEqual(served("/privacy.html", True)[1].count(SHARE), 1)

    def test_flag_off_no_pack_sentence(self):
        st, page = served("/terms.html", False)
        self.assertEqual((st, page.count(OFF)), (200, 1))
        self.assertNotIn("Agency Report Pack", page)
        self.assertNotIn(SHARE, served("/privacy.html", False)[1])


if __name__ == "__main__":
    unittest.main()
