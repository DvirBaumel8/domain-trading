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
# sha256 of each golden case's paid and agency report (HTML, and PDF with golden's fixed date): a change of the paid
# report is always deliberate. Recorded again on 27 Dec 2026, when each fix got its steps.
PAID_AGENCY_PINS = {
    "phoenix-hvac-often": {
        "agency_html": "bfc70ba06f93d24e9d9bbfcbb5597abc27e8fe915dc3a55c0296a2f0644a7eda",
        "agency_pdf": "c4d7ebeea23a0ad202677c38faffe36f910dde0a2f9faee17153ba279e894592",
        "paid_html": "38dd5b373ccef3f07a32207121263bcf784dcf88b63ac0eabb9c131e830f38ed",
        "paid_pdf": "a26d51fb54c34caa34e63552b063737db6e916171eecf5bc5c06866615e7511a",
    },
    "raleigh-blank-engine": {
        "agency_html": "3eb27e3319cdb7d1d7004895b178a47202ebe4159f41f6e1681c2d2270bb93ae",
        "agency_pdf": "fe8c62e1ae48d82f1a00a2b845798a3e28060b67290367e1a195a57f34d657e4",
        "paid_html": "feaa4f7bcff19be63f58f8555d592fc88994a8319ebf13780d19a763bb3553e6",
        "paid_pdf": "50d87f4a5a152d5350e229082eea31948f6bccf940c3ca310d854a1973972cac",
    },
    "raleigh-dental": {
        "agency_html": "010425beb8c20c865fa24e710e5366940aa799106224375db5e780d787c3c863",
        "agency_pdf": "30f1c54aa0765c07ac83f92f0987a38dec6390319c59e0b1220c58ce1727ccd5",
        "paid_html": "165a418856c7a86be12bc0587696088e685492f07f8ee2df65c3cbba103cba5f",
        "paid_pdf": "939959a1e020bfba9448c9ae84bffbd7859da88f7adf9faf3437216e57f0b7c2",
    },
    "raleigh-zero-mentions": {
        "agency_html": "10d97e9985857e7f523235f5c0b48653084860fc38ff69febe434563d3da39e8",
        "agency_pdf": "e302295e588d61baa60b562f3112bb55fbde8a1f0dbe706e5d48a8eca9abdd7a",
        "paid_html": "6e18c8e5c6b28d92fae9f0ba6800c1f2ad23a73aaca155f113bb315c9c854d53",
        "paid_pdf": "313cc9f1e1c7da9c90d5e5150a6e763fe74c79aac7d208f10b41bf1c796350f6",
    },
    "synthetic-dental-often": {
        "agency_html": "3928bf4457cf5c7f3cb1ac09084d4109ffabe50b8241446f24864d8b6fa70951",
        "agency_pdf": "45af72b3bc62b715faa5cde9943f122f642ddeff7dc20d5fbcd32b0368062865",
        "paid_html": "d0154db09046ac11499cde1ceed97c8ca32b172f3913dc5a2fec13b8a368882a",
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
