"""terms.html and privacy.html: the report-use sentence names no agency, and no page file mentions an agency product."""
import pathlib
import unittest

SITE = pathlib.Path(__file__).resolve().parent.parent / "site"
SENTENCE = ("The report we deliver is for you to use in your business. You may not resell, sublicense or redistribute "
            "reports, or offer them as a standalone product to third parties.")


class TermsWording(unittest.TestCase):
    def test_the_sentence_is_in_terms_once(self):
        self.assertEqual((SITE / "terms.html").read_text(encoding="utf-8").count(SENTENCE), 1)

    def test_terms_and_privacy_name_no_agency(self):
        for n in ("terms.html", "privacy.html"):
            self.assertNotIn("agenc", (SITE / n).read_text(encoding="utf-8").lower(), n)


if __name__ == "__main__":
    unittest.main()
