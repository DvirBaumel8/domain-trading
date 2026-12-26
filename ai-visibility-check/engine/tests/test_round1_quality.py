"""CR-avc-round1-quality-2026-12-04: blank answers (C2), per-question rows (C3), sources and run-tied fixes (C4),
presentation (C6), golden-set findings (E), #213 end-to-end (F). $0, offline: mocked openers and fakes only."""
import io, json, os, re, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

from aivis import __main__ as cli
from aivis import jobs, report_pdf, report_parts, sources, stored
from aivis.audit import result_from_saved
from aivis.niches import get_niche
from aivis.order import OrderError
from aivis.parse import find_mentions
from aivis.providers.base import Answer
from aivis.reasons import Finding, build_findings
from aivis.report_pro import render
from aivis.roster import RosterEntry
from aivis.score import other_businesses, score_audit, question_rows, is_blank
from test_register_c5 import ORG, DOC, SOLO, _Resp
from test_sample_fixes import LABEL, RUN, TARGET, result

DATE = "2026-12-04"


_SAMPLE_PAGES = {}


def sample_page(**kw):
    """The anonymised Raleigh render; the string is immutable and the fixture fixed, so each kw set and AVC_/AIVIS_ environment renders once."""
    key = (tuple(sorted(kw.items())), tuple(sorted((k, v) for k, v in os.environ.items() if k.startswith(('AVC_', 'AIVIS_')))))
    if key not in _SAMPLE_PAGES:
        _SAMPLE_PAGES[key] = render(result(), sample=True, anonymize=True, target_label=LABEL, run_note="x", date=DATE, **kw)
    return _SAMPLE_PAGES[key]


def ans(provider, text, prompt="q1", citations=(), mode="web-search"):
    return Answer(provider, "m", prompt, text, list(citations), mode, 0.0, 0, {})


def saved(provider, text, prompt="q1", intent="best", mode="web-search", citations=()):
    return {"provider": provider, "mode": mode, "model": "m", "prompt": prompt, "intent": intent, "text": text,
            "citations": list(citations)}


def small_result(answers, target="Home Dental Co", roster=("Home Dental Co",), niche="dentist", city="Raleigh, NC"):
    return result_from_saved(get_niche(niche), city, target, answers, list(roster))


class C2Blanks(unittest.TestCase):
    def test_raleigh_claude_is_1_of_3_header_13_and_sentence(self):
        res = result()
        claude = next(p for p in res.score.providers if p.provider == "claude")
        self.assertEqual((claude.target_hits, claude.answers), (1, 3))
        self.assertEqual(res.score.total_answers, 13)
        self.assertEqual(res.score.blank_answers, 2)
        page = sample_page()
        self.assertIn("13 AI answers", page)
        self.assertIn("2 answers came back empty and were not counted", page)
        self.assertIn("1/3", page)
        self.assertNotIn("1/5 (20%)</td><td>", page.split("Claude (Anthropic)</td>", 1)[1][:60])
        hits = sum(p.target_hits for p in res.score.providers)
        self.assertEqual(res.score.score, round(100 * sum(p.rate for p in res.score.providers) / 3))
        self.assertEqual(hits, 2)

    def test_blank_never_lowers_an_engine_rate(self):
        t = "Home Dental Co"
        three = [saved("claude", f"1. **{t}**", "q1"), saved("claude", "   \n", "q2"), saved("claude", "1. **Other Dental**", "q3")]
        res = small_result(three)
        (p,) = res.score.providers
        self.assertEqual((p.target_hits, p.answers), (1, 2))
        self.assertAlmostEqual(p.rate, 0.5)
        self.assertEqual(res.score.score, 50)
        self.assertEqual(res.score.blank_answers, 1)

    def test_other_business_share_and_intent_rates_exclude_blank(self):
        three = [saved("claude", "1. **Rival Dental**", "q1", "best"), saved("claude", "", "q2", "service"),
                 saved("claude", "1. **Rival Dental**", "q3", "need")]
        res = small_result(three)
        (o,) = other_businesses(res.records, "Home Dental Co")
        self.assertEqual((o[1], o[2]), (2, 1.0))
        self.assertNotIn("service", res.score.by_intent)

    def test_singular_sentence(self):
        self.assertEqual(report_parts.blank_sentence(1), "1 answer came back empty and was not counted.")
        self.assertEqual(report_parts.blank_sentence(0), "")

    def test_blank_flag_survives_the_stored_round_trip(self):
        res = result()
        back = stored.from_dict(json.loads(stored.dumps(stored.to_dict(res, DATE))))
        self.assertEqual(back.score.blank_answers, 2)
        self.assertEqual(sum(1 for a, _, _ in back.records if is_blank(a)), 2)
        self.assertEqual([o[:3] for o in other_businesses(back.records, TARGET)],
                         [o[:3] for o in other_businesses(res.records, TARGET)])

    def test_re_render_of_an_all_blank_saved_run_still_produces_a_report(self):
        res = small_result([saved("claude", "", "q1"), saved("claude", " ", "q2")])
        page = render(res, date=DATE)
        self.assertIn("2 answers came back empty and were not counted", page)
        self.assertIn("no usable answers", page)

    def test_all_blank_paid_job_is_held_not_delivered(self):
        res = small_result([saved("claude", "", f"q{i}") for i in range(15)])
        alerts = []
        with self.assertRaises(jobs.JobBlank) as cm:
            jobs.check_blanks(res, 15, "ORD-1", alerts.append)
        self.assertFalse(cm.exception.retryable)
        self.assertEqual(len(alerts), 1)
        self.assertIn("held for review", alerts[0])

    def test_build_report_all_blank_returns_no_report_and_alerts(self):
        out, alerts = self._build([""] * 15)
        self.assertIsInstance(out, jobs.JobBlank)
        self.assertEqual(len(alerts), 1)

    def test_build_report_one_blank_of_fifteen_still_delivers(self):
        out, alerts = self._build([""] + ["1. **Rival Dental**"] * 14)
        self.assertIsInstance(out, dict)
        self.assertIn("1 answer came back empty and was not counted", out["report.html"])
        self.assertEqual(alerts, [])

    def test_build_report_over_ten_percent_is_held(self):
        out, _ = self._build(["", ""] + ["1. **Rival Dental**"] * 13)     # 2 of 15 = 13%
        self.assertIsInstance(out, jobs.JobBlank)

    def _build(self, texts):
        """jobs.build_report with run_order replaced by a fake that makes 15 saved-style answers: no engine, no network."""
        order = dict(order_id="ORD-B1", business_name="Home Dental Co", city="Raleigh, NC", niche="plumber",
                     plan="check", paid_ref="x", paid=True, engines=["openai", "gemini", "claude"])
        alerts = []

        def fake_run_order(o, mode, cap_usd, roster, out_dir, providers, render, purpose):
            answers = [saved(["openai", "gemini", "claude"][i // 5], t, f"q{i % 5}") for i, t in enumerate(texts)]
            res = result_from_saved(get_niche("plumber"), o.city, o.business_name, answers, [])
            os.makedirs(os.path.join(out_dir, o.order_id))
            for name, text in (("report.html", render(res)), ("answers.json", "[]"), ("order-log.json", "{}")):
                open(os.path.join(out_dir, o.order_id, name), "w", encoding="utf-8").write(text)
            return res, {"spent_usd": 0.0}
        with mock.patch.dict(jobs.TIERS, {"check": (5, 1)}), mock.patch.object(jobs, "run_order", fake_run_order):
            try:
                return jobs.build_report(order, 5.0, alert=alerts.append), alerts
            except jobs.JobBlank as e:
                return e, alerts


class C3Questions(unittest.TestCase):
    def rows(self):
        return {r["prompt"]: r for r in question_rows(result().records, TARGET)}

    def test_crowns_row_and_the_other_four(self):
        rows = self.rows()
        self.assertEqual(len(rows), 5)
        crowns = rows["Looking for crowns in Dusanun, NC. Any trusted dentists?"]
        self.assertEqual({e: v for e, v in crowns["engines"].items()}, {"gemini": (1, 1), "claude": (1, 1), "openai": (0, 1)})
        for q, r in rows.items():
            if q != "Looking for crowns in Dusanun, NC. Any trusted dentists?":
                self.assertTrue(all(n == 0 for n, _ in r["engines"].values()), q)
                self.assertEqual(len(r["others"]), 2)

    def test_blank_claude_answers_are_not_drawn_as_not_named(self):
        rows = self.rows()
        for q in ("My friend wants highly rated dentists in Dusanun, NC. Suggestions?",
                  "Who does the best emergency dental care in Dusanun, NC?"):
            self.assertEqual(rows[q]["engines"]["claude"], (0, 0))
        page = sample_page()
        tbl = page.split("What was asked, question by question</h2>", 1)[1].split("</table>", 1)[0]
        self.assertEqual(tbl.count("<span class='st na'>No answer</span>"), 2)      # a grey text badge, never "Not named"
        self.assertEqual(tbl.count("<span class='st y'>Named</span>"), 2)

    def test_appear_line(self):
        page = render(result(), anonymize=True, target_label=LABEL, date=DATE)     # a paid report lists the questions
        line = re.search(r"You appear for: (.*?)\. You never appear for: (.*?)</p>", page, re.S)
        self.assertIn("crowns", line.group(1))
        self.assertNotIn("crowns", line.group(2))
        for word in ("gentle", "highly rated", "Invisalign", "emergency"):
            self.assertIn(word, line.group(2))
        # the public sample says it in one line; the table below shows each question (CR quick fixes 18 Dec, item 7)
        self.assertRegex(sample_page(), r"<p class='sub'>This practice appears for 1 of the \d+ questions\.</p>")
        self.assertNotIn("You appear for", sample_page())

    def test_anonymised_section_has_no_real_name_and_guard_still_raises(self):
        res = result()
        section = sample_page().split("What was asked, question by question</h2>", 1)[1].split("<h2>Who AI", 1)[0]
        for n, *_ in other_businesses(res.records, TARGET):
            self.assertNotIn(n.lower(), section.lower())
        res.findings.append(Finding("r", "f", f"see {other_businesses(res.records, TARGET)[0][0]}s", "hygiene", "low"))
        with self.assertRaises(ValueError):
            render(res, sample=True, anonymize=True, target_label=LABEL, run_note="x")

    def test_section_is_a_table_inside_the_single_column_rules(self):
        page = sample_page()
        css = page.split("<style>", 1)[1].split("</style>", 1)[0]
        media = css.split("@media(max-width:640px){", 1)[1].split("@page", 1)[0]
        # CR-avc-redesign-analytics-v1 A2 (M9): the question table is fixed-width on a desktop and one card per question
        # on a phone; words are never cut mid-word; every other table still scrolls sideways in its .tw box
        self.assertIn(".tw{overflow-x:auto", media)
        self.assertIn("table.qt,table.qt tbody,table.qt tr,table.qt td{display:block", media)
        self.assertIn("table.qt{table-layout:fixed}", css.split("@media", 1)[0])
        self.assertIn("table.qt th,table.qt td{overflow-wrap:normal;word-break:normal;hyphens:none}", css)
        self.assertNotIn("anywhere", css)
        sec = page.split("What was asked, question by question</h2>", 1)[1].split("<h2>", 1)[0]
        self.assertEqual(sec.count("<table class='qt'>"), 1)
        self.assertNotIn("tw-hint", page)
        self.assertEqual(page.count("<table>"), page.count("<div class='tw'><table>"))

    def test_pdf_of_the_fixture_is_five_pages_or_fewer(self):
        from pypdf import PdfReader
        pdf = report_pdf.build(result(), DATE, "AI Visibility Check")
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertLessEqual(len(PdfReader(io.BytesIO(pdf)).pages), 5)       # 11 pt body text, every number of the HTML, and the steps of each fix (27 Dec 2026)


class C4Sources(unittest.TestCase):
    def test_zocdoc_is_nowhere_in_the_raleigh_report(self):
        res = result()
        blob = render(res, date=DATE) + " ".join(f.reason + f.fix + f.evidence for f in res.findings) + json.dumps(res.evidence)
        self.assertNotIn("zocdoc", blob.lower())
        self.assertNotIn("zocdoc", report_pdf.build(res, DATE, "B").decode("latin-1").lower())

    def test_every_fix_has_observed_and_one_names_practice_websites(self):
        res = result()
        self.assertTrue(1 <= len(res.findings) <= 5)
        self.assertTrue(all(f.evidence.startswith("Observed:") for f in res.findings))
        self.assertTrue(any("practice websites" in f.evidence for f in res.findings))
        names = " ".join(f.fix + f.reason for f in res.findings).lower()
        for host in re.findall(r"[a-z0-9-]+\.(?:com|org|net)", names):
            self.assertIn(host, {d["host"] for d in res.evidence["domains"]})

    def test_symptom_is_not_a_fix(self):
        self.assertFalse(any("rarely name you" in f.reason for f in result().findings))

    def test_where_ai_got_its_picks_and_vendor_study_label(self):
        page = render(result(), date=DATE)
        self.assertIn("Where AI got its picks", page)
        self.assertIn("practice website", page)
        self.assertIn("No fix below has a proven, stable effect", page)
        self.assertIn("Vendor study:", page)

    def test_quotes_for_top_three_are_real_or_say_none(self):
        ev = result().evidence
        self.assertEqual(len(ev["quotes"]), 3)
        text = " ".join(x["text"] for x in RUN["answers"]).replace("*", "")
        for _, qs in ev["quotes"]:
            for q in qs:
                self.assertIn(q[:20].lower(), text.lower())
        res = small_result([saved("claude", "1. **Rival Dental**", "q1")])
        self.assertIn("no reason was given in the answers", render(res, date=DATE))

    def test_mocked_opener_resolves_gemini_redirects_and_zocdoc_never_appears(self):
        red = "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AAA"
        calls = []

        def opener(url):
            calls.append(url)
            return "https://www.rivalsmiles.example/crowns"
        t = "Home Dental Co"
        res = result_from_saved(get_niche("dentist"), "Raleigh, NC", t,
                                [saved("gemini", "1. **Rival Smiles**", "q1", citations=[red, red.replace("AAA", "BBB")])],
                                [t], citation_opener=opener)
        self.assertEqual([d["host"] for d in res.evidence["domains"]], ["rivalsmiles.example"])
        self.assertEqual(len(calls), 2)
        blob = render(res, date=DATE) + " ".join(f.fix + f.evidence for f in res.findings)
        self.assertNotIn("zocdoc", blob.lower())
        self.assertIn("rivalsmiles.example", blob)
        self.assertNotIn("vertexaisearch", json.dumps(res.evidence["domains"]))

    def test_without_an_opener_nothing_is_fetched_and_redirects_stay_unresolved(self):
        red = "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AAA"
        res = result_from_saved(get_niche("dentist"), "Raleigh, NC", "Home Dental Co",
                                [saved("gemini", "1. **Rival Smiles**", citations=[red])], ["Home Dental Co"])
        self.assertEqual(res.evidence["domains"], [])
        self.assertEqual(res.evidence["unresolved"], 1)

    def test_opener_that_fails_is_safe(self):
        def boom(url):
            raise OSError("no network")
        cnt, un = sources.cited_hosts([(ans("gemini", "x", citations=["https://vertexaisearch.cloud.google.com/a"]), [], "best")], boom)
        self.assertEqual((dict(cnt), un), ({}, 1))

    def test_fixes_never_name_a_site_that_was_not_cited(self):
        res = small_result([saved("claude", "1. **Rival Dental**", citations=["https://healthgrades.com/x"])])
        txt = " ".join(f.fix + f.evidence + f.reason for f in res.findings).lower()
        self.assertIn("healthgrades.com", txt)
        for gone in ("zocdoc", "yelp", "angi"):
            self.assertNotIn(gone, txt)


class C6Presentation(unittest.TestCase):
    @mock.patch.dict(os.environ, {"AVC_SUPPORT_EMAIL": "support@example.com"})
    def test_everything_on_the_anonymised_raleigh_render(self):
        page = sample_page()
        summary = re.search(r"<p class='counted summ'>(.*?)</p>", page).group(1)
        self.assertEqual(len(re.findall(r"[.!?](?:\s|$)", re.sub(r"“[^”]*”", "Q", summary))), 3)
        for name in ("ChatGPT (OpenAI)", "Gemini (Google)", "Claude (Anthropic)"):
            self.assertIn(name, page)
        self.assertNotRegex(page, r"<td>(openai|gemini|claude)</td>")
        self.assertNotIn("<th>Mode</th>", page)
        self.assertIn(report_parts.SCORE_DEFINITION, page)
        self.assertNotIn("register-matched names marked", page)
        self.assertIn("not medical advice", page)
        self.assertRegex(page, r"Report date: 2026-12-04 · Report ID: AVC-[0-9A-F]{8} · Support: <a href='mailto:support@example\.com'>")
        self.assertIn(LABEL, page.split("Business: ", 1)[1][:80])

    def test_mode_column_kept_when_modes_differ(self):
        res = small_result([saved("claude", "1. **A**", mode="web-search"), saved("openai", "1. **A**", mode="model-memory")])
        self.assertIn("<th>Mode</th>", render(res, date=DATE))

    def test_legend_shows_only_with_a_tick(self):
        res = small_result([saved("claude", "1. **Alpha Smiles**")], roster=["Home Dental Co", "Alpha Smiles"])
        page = render(res, date=DATE)
        self.assertIn("register-matched names marked ✓", page)
        self.assertIn("✓ register", page)

    def test_report_id_and_support_are_escaped(self):
        page = render(result(), date=DATE, report_id="<b>x</b>", support_email="a<b>@x.example")
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", page)
        self.assertNotIn("<b>x</b>", page)

    def test_support_email_comes_from_the_environment_only(self):
        with mock.patch.dict(os.environ, {"AVC_SUPPORT_EMAIL": "support@example.com"}):
            self.assertEqual(report_parts.support_email(), "support@example.com")
        with mock.patch.dict(os.environ):
            os.environ.pop("AVC_SUPPORT_EMAIL", None)
            self.assertEqual(report_parts.support_email(), "")
            self.assertNotIn("Support:", render(result(), date=DATE))

    def test_pdf_has_the_display_names_and_no_mode_concept(self):
        from pypdf import PdfReader
        pdf = report_pdf.build(result(), DATE, "AI Visibility Check")
        text = re.sub(r"\s+", " ", " ".join(p.extract_text() for p in PdfReader(io.BytesIO(pdf)).pages))
        for name in ("ChatGPT (OpenAI)", "Gemini (Google)", "Claude (Anthropic)"):
            self.assertIn(name, text)
        self.assertNotIn("Mode", text)
        self.assertIn("2 answers came back empty and were not counted", text)
        self.assertIn("Report ID: AVC-", text)
        self.assertIn("not medical advice", text)

    def test_non_health_niche_has_no_medical_line(self):
        res = small_result([saved("claude", "1. **Rival Rooter**")], niche="plumber")
        self.assertNotIn("medical advice", render(res, date=DATE))


class EGolden(unittest.TestCase):
    def many(self):
        lines = "\n".join(f"{i}. **Unverified Practice Number{chr(65 + i)}**" for i in range(8))
        ans = [saved("claude", f"{lines}\n9. **Alpha Smiles**", f"q{i}") for i in range(2)]
        return small_result(ans, roster=["Home Dental Co", "Alpha Smiles"])

    def pdf_text(self, res):
        from pypdf import PdfReader
        return re.sub(r"\s+", " ", " ".join(p.extract_text() for p in PdfReader(io.BytesIO(report_pdf.build(res, DATE, "B"))).pages))

    def test_pdf_list_equals_html_list_with_unverified_names(self):
        res = self.many()
        top = [o[0] for o in other_businesses(res.records, "Home Dental Co")[:6]]
        html_rows = re.findall(r"<tr><td>([^<]*?)(?: <span class='tag e'>[^<]*</span>)?</td><td><div class='bar'>",
                               render(res, date=DATE).split("Who AI recommends instead</h2>", 1)[1].split("</table>", 1)[0])
        self.assertEqual(html_rows, top)
        self.assertEqual(len(top), 6)
        text = self.pdf_text(res)
        pos = [text.index(n + ":") for n in top]
        self.assertEqual(pos, sorted(pos))
        self.assertEqual([res.score.competitors[i][0] for i in range(6)], top)

    def test_no_empty_fix_heading(self):
        res = small_result([saved("claude", "1. **Home Dental Co**")])
        res.findings = []
        self.assertNotIn("Likely reasons and what to fix", render(res, date=DATE))
        self.assertNotIn("<ol></ol>", render(res, date=DATE))
        self.assertNotIn("Likely reasons and what to fix", self.pdf_text(res))
        self.assertEqual(build_findings(score_audit("Home Dental Co", res.records), get_niche("dentist")), [])

    def test_no_register_trade_never_says_may_not_exist(self):
        res = small_result([saved("claude", "1. **Cool Air Co**\n2. **Frost Bros**")], niche="hvac", target="Home HVAC")
        for page in (render(res, date=DATE), render(res, date=DATE, sample=True, anonymize=True, run_note="x")):
            self.assertNotIn("may not exist", page)
            self.assertIn("named by AI, not verified", page)
        self.assertNotIn("may not exist", self.pdf_text(res))
        self.assertIn("named by AI, not verified", self.pdf_text(res))

    def test_headings_and_advice_are_not_businesses(self):
        text = ("Here is what to know:\n\n### Costs and fees to ask about\n- **Costs and fees to ask about**\n"
                "- **Stay safe in the heat**\n- **Manual J load calculations**\n1. **Kedefen Air Conditioning & Plumbing** - fast\n")
        res = small_result([saved("claude", text)], niche="hvac", target="Home HVAC")
        names = [o[0] for o in other_businesses(res.records, "Home HVAC")]
        self.assertEqual(names, ["Kedefen Air Conditioning & Plumbing"])
        for bad in ("Costs and fees to ask about", "Stay safe in the heat", "Manual J load calculations"):
            self.assertEqual(find_mentions(f"- **{bad}**\n", []), [])

    def test_short_and_long_forms_of_one_name_count_once(self):
        a = [saved("claude", "1. **Kedefen**\n2. **Home HVAC**", "q1"),
             saved("gemini", "1. **Kedefen Air Conditioning & Plumbing**\n2. **Home HVAC**", "q2")]
        res = small_result(a, niche="hvac", target="Home HVAC")
        oth = other_businesses(res.records, "Home HVAC")
        self.assertEqual([(o[0], o[1]) for o in oth], [("Kedefen Air Conditioning & Plumbing", 2)])

    def test_ties_sort_by_lower_label_and_do_not_depend_on_set_order(self):
        texts = ["1. **Zeta Plumbing**\n2. **Alpha Plumbing**\n3. **Mid Plumbing**", "1. **Mid Plumbing**\n2. **Alpha Plumbing**\n3. **Zeta Plumbing**"]
        orders = set()
        for _ in range(2):
            res = small_result([saved("claude", t, f"q{i}") for i, t in enumerate(texts)], niche="plumber", target="Home Rooter")
            oth = other_businesses(res.records, "Home Rooter")
            orders.add(tuple(o[0] for o in oth))
            self.assertEqual([o[0] for o in res.score.competitors], [o[0] for o in oth])
        self.assertEqual(orders, {("Alpha Plumbing", "Mid Plumbing", "Zeta Plumbing")})


# ---- F: #213 end to end, mocked NPPES --------------------------------------------------------------------------
ORG2 = {**ORG, "other_names": [{"organization_name": "OAK STREET SMILES"}]}


def nppes(url, timeout=30, **kw):
    return _Resp(json.dumps({"results": [DOC, SOLO] if "NPI-1" in url else [ORG2]}))


class _Stop(Exception):
    pass


PRACTICE = "Smith Family Dentistry PLLC"
NAMING = {
    "practitioner": "1. **Dr. Jane Smith**\n2. **Rival Smiles Dental**",
    "practitioner_dds": "1. **Jane Smith, DDS**\n2. **Rival Smiles Dental**",
    "alias": "1. **Oak Street Smiles**\n2. **Rival Smiles Dental**",
    "address": "1. **The Friendly Dentist** (4.9 stars)\n   10 Oak Street, Suite 4, Raleigh\n2. **Rival Smiles Dental**",
}


class F213EndToEnd(unittest.TestCase):
    TARGET = "Zed Dental"

    def rosters(self):
        import argparse
        out = {}
        with mock.patch("urllib.request.urlopen", nppes):
            out["_roster"] = cli._roster(argparse.Namespace(roster="nppes", roster_limit=100, city="Raleigh, NC",
                                                             niche="dentist"), get_niche("dentist"))
            order = dict(order_id="ORD-2", business_name=self.TARGET, city="Raleigh, NC", niche="dentist", plan="check",
                         paid_ref="x", paid=True)
            with mock.patch.object(jobs, "run_order", side_effect=_Stop) as m:
                with self.assertRaises(jobs.JobFailed):
                    jobs.build_report(order, 5.0)
            out["jobs"] = m.call_args.kwargs["roster"]
        with tempfile.TemporaryDirectory() as d:
            intake = os.path.join(d, "i.json")
            json.dump(dict(order_id="ORD-1", business_name=self.TARGET, city="Raleigh, NC", niche="dentist", plan="check",
                           paid_ref="x", paid=True), open(intake, "w"))
            a = argparse.Namespace(intake=intake, mode="paid", dry_run=False, allow_unpaid=False, cap=None, out=d,
                                   roster="", pilot=False, fresh=False, approve_fresh_paid=False)
            with mock.patch("urllib.request.urlopen", nppes), \
                    mock.patch("aivis.order.run_order", side_effect=OrderError("stop")) as m, \
                    self.assertRaises(SystemExit):
                cli.cmd_order(a)
            out["cmd_order"] = m.call_args.kwargs["roster"]
        return out

    def test_every_caller_confirms_by_practitioner_alias_and_address(self):
        for caller, roster in self.rosters().items():
            self.assertTrue(all(isinstance(e, RosterEntry) for e in roster), caller)
            for how, text in NAMING.items():
                res = result_from_saved(get_niche("dentist"), "Raleigh, NC", self.TARGET,
                                        [saved("claude", text)], roster)
                oth = other_businesses(res.records, self.TARGET)
                confirmed = [o[0] for o in oth if o[3]]
                self.assertIn(PRACTICE, confirmed, (caller, how))
                page = render(res, date=DATE)
                unconf = re.findall(r"<span class='chip'>(.*?)</span>", page.split("Could not confirm; check these yourself</h2>", 1)[1].split("</details>", 1)[0])
                self.assertNotIn(PRACTICE, unconf, (caller, how))
                self.assertEqual(unconf, ["Rival Smiles Dental"])
                self.assertNotIn(self.TARGET, confirmed + unconf)
                x = len(confirmed)
                self.assertEqual(x + len(unconf), len(oth))
                self.assertIn(f"<b>{x} of {len(oth)}</b>", page)

    def test_the_target_is_in_none_of_x_y_or_unconfirmed(self):
        roster = self.rosters()["_roster"]
        res = result_from_saved(get_niche("dentist"), "Raleigh, NC", self.TARGET,
                                [saved("claude", f"1. **{self.TARGET}**\n2. **Dr. Jane Smith**\n3. **Rival Smiles Dental**")], roster)
        oth = other_businesses(res.records, self.TARGET)
        self.assertEqual(sorted(o[0] for o in oth), sorted([PRACTICE, "Rival Smiles Dental"]))
        page = render(res, date=DATE)
        self.assertNotIn(f"<li>{self.TARGET}</li>", page)
        self.assertIn("<b>1 of 2</b>", page)

    def test_fixture_x_still_4_on_the_name_only_roster(self):
        oth = other_businesses(result().records, TARGET)
        self.assertEqual(sum(1 for o in oth if o[3]), 4)
        self.assertEqual(len(oth), 48)


if __name__ == "__main__":
    unittest.main()
