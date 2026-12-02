"""terms.html describes the free quick check as using live web search (owner-approved 2 Dec 2026)."""
import pathlib
import unittest

TERMS = pathlib.Path(__file__).resolve().parent.parent / "site" / "terms.html"


class TermsFreeCheckWording(unittest.TestCase):
    def test_free_check_uses_live_web_search(self):
        text = TERMS.read_text(encoding="utf-8")
        self.assertNotIn("without live web search", text)
        self.assertIn("with live web search", text)


if __name__ == "__main__":
    unittest.main()
