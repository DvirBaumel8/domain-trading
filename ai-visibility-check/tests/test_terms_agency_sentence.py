import hashlib
import pathlib
import unittest

TERMS = pathlib.Path(__file__).resolve().parent.parent / "site" / "terms.html"
OLD = ("You may not resell our reports or our methods as your own product "
       "except under a separate agency agreement with us.")
NEW = ("If you bought an Agency Report Pack, you may deliver each report to the one client business "
       "it was made for, under your own brand. You may not resell, sublicense or redistribute reports "
       "otherwise, or offer them as a standalone product to third parties.")
OLD_FREE = ("The free quick check may use a single AI model answering from its own memory, without live web search. "
            "That result can differ from what you see in ChatGPT or in a paid report. We label the method on the result.")
NEW_FREE = ("The free quick check asks a single AI model one question, with live web search. "
            "That result can differ from what you see in ChatGPT or in a paid report, "
            "because AI answers change from one ask to the next. We label the method on the result.")
# the monthly fix-pack sentence deleted from the file by the Polar compliance CR (12 Dec 2026), restored for the hash
SERVICE_END = "send you a written report and a list of possible fixes.</p>"
OLD_FIXPACK = (" The monthly plan repeats the same questions and includes a done-for-you fix pack as described on the site at "
               "the time you order.")
# sha256 of terms.html before this change (with OLD in place of NEW)
ORIGINAL_SHA256 = "e3d5098db4e4502a96632837282b9b220283ac843914e178780b3f7a1d76f5af"


class TermsAgencySentence(unittest.TestCase):
    def setUp(self):
        self.raw = TERMS.read_bytes()
        self.text = self.raw.decode("utf-8")

    def test_new_sentence_once(self):
        self.assertEqual(self.text.count(NEW), 1)

    def test_old_wording_gone(self):
        self.assertNotIn("separate agency agreement", self.text)
        self.assertNotIn(OLD, self.text)

    def test_rest_of_page_unchanged(self):
        self.assertEqual(self.text.count(SERVICE_END), 1)
        restored = (self.text.replace(NEW, OLD).replace(NEW_FREE, OLD_FREE)
                    .replace(SERVICE_END, SERVICE_END[:-4] + OLD_FIXPACK + "</p>").encode("utf-8"))
        self.assertEqual(hashlib.sha256(restored).hexdigest(), ORIGINAL_SHA256)


if __name__ == "__main__":
    unittest.main()
