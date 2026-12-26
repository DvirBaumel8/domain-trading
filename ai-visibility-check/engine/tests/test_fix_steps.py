"""The fixes are tied to the business (27 Dec 2026): every step is a question asked, a page AI cited, or text made from the order."""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), HERE]

from aivis import sources, stored
from aivis.audit import result_from_saved
from aivis.niches import NICHES, get_niche
from aivis.reasons import MAX_PAGES, MAX_QUESTIONS, SCHEMA_TYPE, build_findings, missed_questions
from aivis.report_pro import render, step_text
from aivis.score import other_businesses
from test_findings_r3 import ANSWERS, CITY, TARGET, _pdf_text, res


class Site:
    fetched, blocked_bots, has_local_schema, mentions_city, title, url = True, [], False, False, "Home </script>", "https://kizeban.example/"


def saved(prompt, intent, text, cites=()):
    return {"provider": "claude", "mode": "web-search", "model": "m", "prompt": prompt, "intent": intent, "text": text, "citations": list(cites)}


class Steps(unittest.TestCase):
    def test_every_question_and_page_in_a_step_is_from_this_run(self):
        asked = {a["prompt"] for a in ANSWERS}
        cited = {sources.page_of(c) for a in ANSWERS for c in a.get("citations") or []}
        steps = [s for f in res().findings for s in f.steps]
        self.assertGreater(len(steps), 8)
        for s in steps:
            for q in re.findall(r"“([^”]+)”", s):
                self.assertIn(q, asked)
            for p in re.findall(r"https://\S+[^\s.,;:)]/?", s):
                self.assertTrue({p, p + "/"} & cited, p)

    def test_the_questions_are_missed_ones_of_different_kinds(self):
        missed = missed_questions(res().records, TARGET)
        self.assertEqual(len({i for _, i, _, _ in missed[:MAX_QUESTIONS]}), MAX_QUESTIONS)
        for q, _, others, _ in missed:
            self.assertTrue(others)
            self.assertNotIn(TARGET, others)

    def test_a_business_that_ai_often_names_still_gets_the_questions_it_misses(self):
        ans = [saved(f"q{i}", "service", f"1. **{TARGET}**\n2. **Alpha Smiles Dental**") for i in range(4)]
        ans += [saved("Who does crowns?", "service", "1. **Alpha Smiles Dental**", ["https://alphasmiles.example.com/crowns?utm_source=x#a"])]
        r = result_from_saved(get_niche("dentist"), CITY, TARGET, ans, [])
        self.assertGreater(r.score.score, 50)
        self.assertEqual(r.findings[0].reason, "AI never named you for 1 of the 5 questions.")
        self.assertEqual(r.findings[0].steps, ["“Who does crowns?” AI named Alpha Smiles Dental here and cited https://alphasmiles.example.com/crowns."])

    def test_the_website_fixes_carry_text_to_paste(self):
        r = res()
        fs = build_findings(r.score, get_niche("dentist"), signals=Site(), others=other_businesses(r.records, TARGET), evidence=r.evidence,
                            records=r.records, target=TARGET, city=CITY)
        schema = next(f for f in fs if "structured data" in f.reason).steps[0]
        data = json.loads(schema[schema.index("{"):])
        self.assertEqual((data["@type"], data["name"], data["url"], data["address"]["addressLocality"], data["address"]["addressRegion"]),
                         ("Dentist", TARGET, Site.url, "Raleigh", "NC"))
        self.assertIn(f"{TARGET} | Dentist in {CITY}", next(f for f in fs if "which city" in f.reason).steps[0])
        self.assertLessEqual(set(SCHEMA_TYPE), set(NICHES))

    def test_both_reports_show_the_steps_and_a_stored_report_keeps_them(self):
        r = res()
        page, pdf = render(r, date="2026-12-08"), _pdf_text(r)
        for f in r.findings:
            for s in f.steps:
                q = re.findall(r"“([^”]+)”", s)
                if q:
                    self.assertIn(q[0].split("'")[0], page)
                    self.assertIn(q[0].split("'")[0], re.sub(r"\s+", " ", pdf))
        self.assertEqual(stored.from_dict(json.loads(stored.dumps(stored.to_dict(r, "2026-12-08")))).findings, r.findings)
        old = stored.to_dict(r, "2026-12-08")
        for f in old["findings"]:
            del f["steps"]          # a report stored before the steps existed
        self.assertEqual(stored.from_dict(old).findings[0].steps, [])

    def test_an_anonymized_report_hides_cited_addresses(self):
        s = "Alpha: AI cited https://alpha.com/x/ (cited in 2 answers) and https://www.yelp.com/biz/alpha-dental."
        self.assertEqual(step_text(s, True), "Alpha: AI cited a practice page (address hidden here) (cited in 2 answers) and a page on yelp.com.")
        self.assertEqual(step_text(s), s)

    def test_only_pages_a_reader_can_open(self):
        for url in ("https://vertexaisearch.cloud.google.com/grounding-api-redirect/A", "javascript:alert(1)", "https://a.com/" + "x" * 200,
                    'https://a.com/"><b>', "https://localhost/x", "", None, "http://[bad"):
            self.assertEqual(sources.page_of(url), "", url)
        self.assertEqual(sources.page_of("http://A.com?a=1&utm_source=openai&srsltid=2#x"), "https://a.com/?a=1")
        pages = [s for f in res().findings if f.reason.startswith("Directory") for s in f.steps]
        self.assertLessEqual(len(pages), MAX_PAGES)


if __name__ == "__main__":
    unittest.main()
