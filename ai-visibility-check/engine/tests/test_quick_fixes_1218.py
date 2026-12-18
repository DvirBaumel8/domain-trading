"""CR-avc-homepage-sample-quick-fixes-2026-12-18, engine side: the sample's third person, the readable-quote rule, the
question-phrase name filter, and paid and agency reports byte-identical to before the CR (they keep "you").
Stored fixtures only; no network, no AI call."""
import hashlib, os, sys, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))
import golden  # noqa: E402
from aivis import report_parts as rp, report_pdf, report_pro  # noqa: E402
from aivis.audit import result_from_saved  # noqa: E402
from aivis.niches import get_niche  # noqa: E402
from aivis.parse import Found, Mention, drop_question_phrases, question_phrases  # noqa: E402

DATE = "2026-12-18"
AGENCY = dict(brand="Northwind Digital", accent="#1D4ED8", prepared_for="Client Co")
# sha256 of each golden case's paid and agency report (HTML, and PDF with golden's fixed date) as rendered at a2f46efd,
# the commit before this CR: the CR changes the public sample only.
PAID_AGENCY_PINS = {
    "phoenix-hvac-often": {
        "agency_html": "4688ed79bd8cee44beba8a471a4db0231317365b22e7aa244a75960d4f74599b",
        "agency_pdf": "717208f4248198c8dcbac2ebf393f3bec9f08e39870f9504c06970720a9eb757",
        "paid_html": "2469d1998b43a32e759663cbb95f9145cd38d851b22c01dfa18b0e6375d57e3e",
        "paid_pdf": "bf6bed4fb47999e2111d828882b72c8b223d59cf83c3c914a33c43cb6b2ec2fa",
    },
    "raleigh-blank-engine": {
        "agency_html": "20e84c8239cd951755a7575d457bb62ddee57b52f8b118b2d2cd06b613f2811c",
        "agency_pdf": "b447973c1097cf976a7836e348559832c355cbe909f9a8ff1579d9da168b44e6",
        "paid_html": "c35e7c91de6de166252ced665b28f8e407b5f6e0488516da970d83863743ca34",
        "paid_pdf": "21a4dbfe9418e46fe7e364f96ad55f7205dccfb15efc147bd06d3ee2f6e1d8d8",
    },
    "raleigh-dental": {
        "agency_html": "833c4f497ab47d145636f7973b9a7c9b8e3c7d30c04c8ed9ae2857a5512b04c4",
        "agency_pdf": "8932e236a3328ededbae6368efcc681f6644ba71a223a8b252945f38a06d4753",
        "paid_html": "9e9a616b36a66137ff2b3f448fb3b84def8cadef1501287fc99dbe37370cbc43",
        "paid_pdf": "79e878c084925ba91949ed1ae7aacc1bd0247676e04e2b108543bae3945f5d2b",
    },
    "raleigh-zero-mentions": {
        "agency_html": "14ee58fbb9e325a86c87b7db11ebe31a9a47c0f2b1372ccaae26f626324ebabb",
        "agency_pdf": "0bdbbb152d872e64e7f82bb934652f0ece714263d5a293712dac3473d42e5c66",
        "paid_html": "04565e46c62305f9ccc17bef4c48a5650c446084ce5434196624bd6274f6f745",
        "paid_pdf": "82f93786e590be5684b119a5d0a088d518fa39dc8ced86d31fcf6eee1fa34d89",
    },
    "synthetic-dental-often": {
        "agency_html": "ea4ed9599baa75ef9caefda809c7726ca8998055fb0af4d48972ac773cd5890c",
        "agency_pdf": "45af72b3bc62b715faa5cde9943f122f642ddeff7dc20d5fbcd32b0368062865",
        "paid_html": "af7129dc9b934ff3bd7d7f03fa7e4c81acf78fdd5497a1bcddb32079ea2becfb",
        "paid_pdf": "5194f068fc99bf16c150b226d39bcea9db7db5b21528720dba10bec37d5f480b",
    },
}


def golden_result(case):
    fx, answers, roster = golden.load_answers(case)
    res = result_from_saved(get_niche(case["niche"]), fx["city"], case["target"], answers, roster)
    res.score.competitors = sorted(res.score.competitors, key=lambda c: (-c[1], c[0]))
    return res


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


class PaidAndAgencyUnchanged(unittest.TestCase):
    def setUp(self):
        p = mock.patch.dict(os.environ)
        p.start()
        self.addCleanup(p.stop)
        os.environ.pop("AVC_SUPPORT_EMAIL", None)

    def test_5_golden_paid_and_agency_reports_are_byte_identical(self):
        cases = golden.load_cases()
        self.assertEqual(sorted(c["id"] for c in cases), sorted(PAID_AGENCY_PINS))
        for case in cases:
            res = golden_result(case)
            undo = golden._fixed_pdf_date()
            try:
                got = {"paid_html": sha(report_pro.render(res, date=DATE)),
                       "agency_html": sha(report_pro.render(res, date=DATE, **AGENCY)),
                       "paid_pdf": sha(report_pdf.build(res, DATE, "AI Visibility Check")),
                       "agency_pdf": sha(report_pdf.build(res, DATE, AGENCY["brand"], accent=AGENCY["accent"],
                                                          prepared_for=AGENCY["prepared_for"]))}
            finally:
                undo()
            self.assertEqual(got, PAID_AGENCY_PINS[case["id"]], case["id"])

    def test_5_paid_and_agency_still_say_you(self):
        case = next(c for c in golden.load_cases() if c["id"] == "raleigh-dental")
        res = golden_result(case)
        for page in (report_pro.render(res, date=DATE), report_pro.render(res, date=DATE, **AGENCY)):
            for words in ("<th>Named you</th>", "You appear for:", "You never appear for:", rp.NO_PROOF,
                          "We report how often you are named", "instead of you"):
                self.assertIn(words, page)
            self.assertNotIn(rp.SAMPLE_SCORE_LINE, page)
            self.assertNotIn("This practice appears for", page)


class ThirdPerson(unittest.TestCase):
    def test_sentences(self):
        for paid, sample in (
                ("AI named other businesses instead of you: Practice A (18%).",
                 "AI named other businesses instead of this practice: Practice A (18%)."),
                ("Observed: you were named in 0% of answers.", "Observed: this practice was named in 0% of answers."),
                ("No cited page looked like your own site or listing.",
                 "No cited page looked like this practice's own site or listing."),
                ("Your website was not part of this check.", "The practice's website was not part of this check."),
                ("Give each service you offer its own page on your site",
                 "Give each service it offers its own page on the practice's site"),
                ("Could not confirm; check these yourself", "Could not confirm; check these by hand"),
                ("Not you.", "Not this practice.")):
            self.assertEqual(rp.third_person(paid), sample)

    def test_quotes_stay_as_asked(self):
        text = "None named you (for example \u201cCan you recommend a dentist?\u201d)."
        self.assertEqual(rp.third_person(text), "None named this practice (for example \u201cCan you recommend a dentist?\u201d).")

    def test_the_no_guarantee_sentence_keeps_its_meaning(self):
        self.assertEqual(rp.third_person(rp.NO_PROOF), rp.NO_PROOF.replace("whether AI names you", "whether AI names this practice"))
        self.assertNotIn("guarantee", rp.SAMPLE_SCORE_LINE.lower())      # the claims lint; no ranking promise either


class ReadableQuote(unittest.TestCase):
    def test_fragments_left_by_a_cut_name_are_dropped(self):
        for q in ("DDS (4.9 from 17 reviews).", "DDS has 4.9 stars from 18 reviews.", "PLLC offers same-day crowns.",
                  "has 4.9 stars."):
            self.assertFalse(rp.readable_quote(q), q)
        for q in ("Known for gentle care and short waits.", "4.9 stars from 120 reviews and same-day crowns.",
                  "\u201cBest dentist in town\u201d, one reviewer says."):
            self.assertTrue(rp.readable_quote(q), q)

    def test_only_anonymized_reports_filter(self):
        ev = {"quotes": [["Jane Roe", ["DDS (4.9 from 17 reviews).", "Known for gentle care."]], ["Target", ["x"]]]}
        self.assertEqual(report_pro.rp_quotes(ev, "Target", True), [("Jane Roe", ["Known for gentle care."])])
        self.assertEqual(report_pro.rp_quotes(ev, "Target", False),
                         [("Jane Roe", ["DDS (4.9 from 17 reviews).", "Known for gentle care."])])


class QuestionPhrases(unittest.TestCase):
    QS = question_phrases(["Need help with dental anxiety in Raleigh, NC - who do you recommend?",
                           "Who is a gentle dentist in Raleigh, NC?"])

    def test_an_unverified_question_phrase_is_not_a_business(self):
        ms = Found([Mention("Dental Anxiety", 1), Mention("Oak Street Smiles", 2), Mention("Gentle Dentist", 3, "GENTLE DENTIST PA")])
        out = drop_question_phrases(ms, self.QS)
        self.assertIs(out, ms)
        self.assertEqual([m.raw for m in ms], ["Oak Street Smiles", "Gentle Dentist"])     # a register match is kept
        self.assertEqual(ms.dropped, 1)

    def test_a_name_that_only_shares_a_word_is_kept(self):
        ms = Found([Mention("Anxiety Free Dental Care", 1), Mention("Raleigh Dental Arts", 2)])
        drop_question_phrases(ms, self.QS)
        self.assertEqual(len(ms), 2)

    def test_no_questions_no_change(self):
        ms = Found([Mention("Dental Anxiety", 1)])
        self.assertEqual(len(drop_question_phrases(ms, [])), 1)


if __name__ == "__main__":
    unittest.main()
