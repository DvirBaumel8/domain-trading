"""CR-avc-paid-quality-r3 R3-3: findings from this run (C1 to C6). Replays the stored Raleigh answers: no network, no lookup."""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from aivis import sources
from aivis.audit import result_from_saved
from aivis.niches import get_niche
from aivis.reasons import MAX_FIXES, build_findings
from aivis.report_pro import render
from aivis.report_pdf import build as build_pdf
from aivis.score import other_businesses

R3 = os.path.join(HERE, "fixtures", "golden", "r3")
CITY, TARGET = "Raleigh, NC", "Kizeban Dental"
with open(os.path.join(R3, "raleigh-r3-answers.json"), encoding="utf-8") as _f:
    ANSWERS = json.load(_f)
_RES = {}


def res():
    if "r" not in _RES:
        # the opener stands in for the 25 lookups the live run made (sources.MAX_LOOKUPS); it never touches the network
        _RES["r"] = result_from_saved(get_niche("dentist"), CITY, TARGET, ANSWERS, [],
                                      citation_opener=lambda u: "https://www.dentistsranked.com/x")
    return _RES["r"]


def text(f):
    return " ".join((f.reason, f.fix, f.evidence))


class RunSpecific(unittest.TestCase):
    def test_c1_top_competitor_with_share_and_a_real_question(self):
        r = res()
        top = other_businesses(r.records, TARGET)[0]
        who = [f for f in r.findings if f.reason.startswith("AI named other businesses instead of you")]
        self.assertEqual(len(who), 1)
        self.assertIn(f"{top[0]} ({top[2]:.0%})", who[0].reason)
        self.assertIn(f"{top[0]} ({top[2]:.0%})", who[0].evidence)
        miss = [f for f in r.findings if "never you for" in f.reason]
        self.assertEqual(len(miss), 1)
        asked = {a["prompt"] for a in ANSWERS}
        quoted = re.findall(r"“([^”]+)”", miss[0].evidence)
        self.assertTrue(quoted and all(q in asked for q in quoted), quoted)
        self.assertIn("none named you", miss[0].evidence)

    def test_c1_no_junk_name_in_a_finding(self):
        with open(os.path.join(R3, "raleigh-r3-name-labels.json"), encoding="utf-8") as f:
            junk = json.load(f)["junk"]
        names = [o[0] for o in other_businesses(res().records, TARGET)[:3]]
        who = [f for f in res().findings if f.reason.startswith("AI named other businesses instead of you")][0]
        for n in names:
            self.assertIn(n, who.reason)
            self.assertNotIn(n, junk)
        self.assertEqual(len(re.findall(r"\(\d+%\)", who.reason)), 3)

    def test_c2_reddit_is_never_claimed_and_dentistsranked_is_a_directory(self):
        self.assertEqual(sources.host_type("dentistsranked.com"), "directory")
        self.assertEqual(sources.host_type("www.threebestrated.com"), "directory")
        for f in res().findings:
            self.assertNotRegex(text(f).lower(), r"claim[^.]*reddit\.com")
        listing = [f for f in build_findings(res().score, get_niche("dentist"), evidence={"domains": [
            {"host": "reddit.com", "count": 9, "type": "review"}, {"host": "yelp.com", "count": 3, "type": "review"}]})
            if f.reason.startswith("Directory and review")]
        self.assertEqual(len(listing), 1)
        self.assertNotIn("claim and complete your listing on reddit.com", listing[0].fix.lower())
        self.assertNotIn("reddit.com", listing[0].fix)
        self.assertIn("Also cited", listing[0].evidence)
        self.assertIn("reddit.com (9x)", listing[0].evidence)

    def test_c3_no_website_and_a_low_score_says_the_website_was_not_read(self):
        r = res()
        self.assertLess(r.score.score, 20)
        site = [f for f in r.findings if f.reason == "Your website was not part of this check."]
        self.assertEqual(len(site), 1)
        self.assertIn("reply to the report email", site[0].fix)
        self.assertIn("no website was given", site[0].evidence)

        class Sig:         # a website that was read
            fetched, blocked_bots, has_local_schema, mentions_city = True, [], True, True
        with_site = build_findings(r.score, get_niche("dentist"), signals=Sig(), others=other_businesses(r.records, TARGET),
                                   evidence=r.evidence, records=r.records, target=TARGET)
        self.assertFalse([f for f in with_site if "website was not part" in f.reason])

    def test_c4_unresolved_line_for_this_run_not_for_a_small_share(self):
        ev = res().evidence
        self.assertEqual((ev["unresolved"], ev["cited"] + ev["unresolved"]), (1276, 1983))
        want = "1,276 of 1,983 cited sources could not be read (Gemini redirect links); this list covers the rest."
        self.assertEqual(sources.unresolved_line(ev), want)
        self.assertIn(want, render(res(), sample=False, date="2026-12-08"))
        self.assertIn(want, re.sub(r"\s+", " ", _pdf_text(res())))
        self.assertEqual(render(res(), sample=False, date="2026-12-08").count(want), 1)
        self.assertEqual(re.sub(r"\s+", " ", _pdf_text(res())).count(want), 1)
        self.assertFalse([f for f in res().findings if "could not be read" in text(f)])
        small = dict(ev, unresolved=100)
        self.assertEqual(sources.unresolved_line(small), "")
        self.assertEqual(sources.unresolved_line({"cited": 10, "unresolved": 0}), "")

    def test_c5_every_finding_has_observed_names_only_cited_hosts_and_at_most_five(self):
        r = res()
        self.assertLessEqual(len(r.findings), MAX_FIXES)
        cited = {d["host"] for d in r.evidence["domains"]}
        for f in r.findings:
            self.assertIn("Observed:", f.evidence)
            for host in re.findall(r"\b[\w-]+(?:\.[\w-]+)*\.(?:com|org|net|gov|edu)\b", text(f)):
                self.assertIn(host, cited, text(f))
            self.assertNotRegex(text(f).lower(), r"rank(?:ing)? (?:first|#1|higher|guarantee)|guarantee")

    def test_c6_a_business_named_in_every_answer_is_unchanged(self):
        ans = [{"provider": p, "mode": "web-search", "model": "m", "prompt": f"q{i}", "intent": "best",
                "text": f"1. **{TARGET}**\n2. **Alpha Smiles Dental**"} for i in range(3) for p in ("openai", "claude")]
        r = result_from_saved(get_niche("dentist"), CITY, TARGET, ans, [])
        self.assertEqual(r.score.score, 100)
        plain = build_findings(r.score, get_niche("dentist"), others=other_businesses(r.records, TARGET), evidence=r.evidence)
        self.assertEqual(r.findings, plain)
        self.assertEqual(r.findings, [])


def _pdf_text(r):
    import io
    from pypdf import PdfReader
    return " ".join(p.extract_text() for p in PdfReader(io.BytesIO(build_pdf(r, "2026-12-08", "AI Visibility Check"))).pages)


if __name__ == "__main__":
    unittest.main()
