"""CR-avc-sample-raleigh-2026-12-04, Part B: mobile CSS, anonymize, name parser, register match, one count.
Fixture: tests/fixtures/raleigh (anonymized raw run, 15 answers, 320-name register). No network, no engine calls."""
import csv, json, os, re, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from aivis import roster as roster_mod
from aivis.audit import result_from_saved
from aivis.niches import get_niche
from aivis.parse import find_mentions, normalize
from aivis.reasons import Finding
from aivis.report_pro import CSS, render
from aivis.score import other_businesses

FIX = os.path.join(os.path.dirname(__file__), "fixtures", "raleigh")
LABEL = "A general dental practice"


def _json(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return json.load(f)


RUN = _json("raleigh-run-anon.json")
EXPECTED = _json("raleigh-expected-names.json")
ROSTER = [r["name"] for r in csv.DictReader(open(os.path.join(FIX, "roster-anon.csv"), encoding="utf-8"))]
TARGET, CITY = RUN["target"], RUN["city"]


def mentions():
    return [(a, find_mentions(a["text"], ROSTER, city=CITY)) for a in RUN["answers"]]


def distinct():
    out = {}
    for _, ms in mentions():
        for m in ms:
            out.setdefault(m.roster_name or normalize(m.raw), m)
    return out


def result():
    return result_from_saved(get_niche("dentist"), CITY, TARGET, RUN["answers"], ROSTER)


def media_block(css):
    i = css.index("@media(max-width:640px)")
    depth, j = 0, css.index("{", i)
    for k in range(j, len(css)):
        depth += css[k] == "{"
        depth -= css[k] == "}"
        if depth == 0:
            return css[i:k + 1]


class Mobile(unittest.TestCase):
    def test_media_block_is_single_column_and_narrow(self):
        html = render(result(), sample=True, anonymize=True, target_label=LABEL, run_note="x")
        blk = media_block(html)
        self.assertIn(blk, CSS)
        self.assertRegex(blk, r"\.grid\{[^}]*grid-template-columns:1fr")
        self.assertRegex(blk, r"\.kpis\{[^}]*grid-template-columns:1fr")
        self.assertNotIn("anywhere", blk)          # CR-avc-redesign-analytics-v1 (M9): no mid-word breaks
        for m in re.finditer(r"(?<![-\w])(?:min-)?width:\s*(\d+)px", blk):
            self.assertLessEqual(int(m.group(1)), 360)

    def test_ribbon_does_not_cover_the_title(self):
        self.assertRegex(media_block(CSS), r"\.ribbon\{[^}]*position:static")

    def test_public_sample_has_the_same_block(self):
        site = os.path.join(os.path.dirname(__file__), "..", "..", "site", "sample-report.html")
        self.assertIn(media_block(CSS), open(site, encoding="utf-8").read())


class Anonymize(unittest.TestCase):
    _default = None

    def html(self, res=None):
        if res is None:                               # the default render is only read: render it once per class
            if Anonymize._default is None:
                Anonymize._default = render(result(), sample=True, anonymize=True, target_label=LABEL, run_note="x")
            return Anonymize._default
        return render(res, sample=True, anonymize=True, target_label=LABEL, run_note="x")

    def test_no_name_leaks_anywhere(self):
        page = self.html().lower()
        names = {x for _, ms in mentions() for m in ms if m.roster_name != TARGET for x in (m.raw, m.roster_name) if x}
        names = {n for n in names if len(re.sub(r"[^A-Za-z]", "", n)) >= 4 and n.lower() != TARGET.lower()}
        self.assertGreater(len(names), 40)
        for n in names:
            self.assertNotIn(n.lower(), page, n)
        self.assertNotIn(TARGET.lower(), page)
        # round 2: the city, and the words of a name (half a name inside a quote), not only the whole names
        self.assertNotIn(CITY.split(",")[0].lower(), page)
        from aivis.report_pro import _distinctive
        words = {w.lower() for n in names for w in _distinctive(n)}
        self.assertGreater(len(words), 40)
        for w in words:
            self.assertIsNone(re.search(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", page), w)

    def test_evidence_line_uses_aliases(self):
        page = self.html()
        self.assertRegex(page, r"Observed: across the answers counted, AI named Practice [A-Z]+ \(\d+%\)")
        self.assertRegex(page, r"AI named Practice [A-Z]+ and Practice [A-Z]+ here")

    def test_a_finding_that_still_carries_a_name_makes_render_raise(self):
        res = result()
        name = other_businesses(res.records, TARGET)[0][0]
        res.findings.append(Finding("r", "f", f"see {name}s", "hygiene", "low"))   # the name is glued to a letter
        with self.assertRaises(ValueError):
            self.html(res)

    def test_not_anonymized_keeps_names(self):
        res = result()
        name = other_businesses(res.records, TARGET)[0][0]
        self.assertIn(name, render(res, sample=True, run_note="x"))


class Parser(unittest.TestCase):
    def test_distinct_names_drop_from_134(self):
        n = len(distinct())
        self.assertGreaterEqual(n, 38)
        self.assertLessEqual(n, 50)

    def test_expected_names_still_found(self):
        have = {normalize(k) for k in distinct()}
        want = {normalize(x) for x in EXPECTED}
        self.assertGreaterEqual(len(want & have), 40)

    def test_junk_is_not_counted(self):
        have = {normalize(k) for k in distinct()} | {normalize(m.raw) for m in distinct().values()}
        for junk in ("(919) 555-0010", "4.8 stars", "$49 exam and X-rays", "Address:", "Why they stand out:",
                     "Go to the ER now", "How to vet a dentist", "with a fever", "orthodontist", "$1,200 to $1,800+",
                     "Invisalign Elite Preferred Provider", "Prosthodontist", "Tip before booking:"):
            self.assertNotIn(normalize(junk), have, junk)
        for k in have:
            self.assertNotRegex(k, r"^\d")                      # no phone, price, rating or street address

    def test_filter_rules_on_small_texts(self):
        def got(text, roster=()):
            return [m.raw for m in find_mentions(text, roster)]
        self.assertEqual(got("**Address:** 1 Main St\n**Phone:** (919) 555-0100"), [])
        self.assertEqual(got("* **Why they stand out:** good\n* **Tip before booking:** ask"), [])
        self.assertEqual(got("**Monday–Friday 8 a.m.–8 p.m.**"), [])
        self.assertEqual(got("**Diamond Plus (Top 1%) Invisalign Provider**"), [])
        self.assertEqual(got("**Dr. Kefanun E. Nesusen**"), ["Dr. Kefanun E. Nesusen"])
        self.assertEqual(got("**Rodimin Dental** — Dr. Foo Bar"), ["Rodimin Dental"])
        self.assertEqual(got("**Rodimin Dental (North Dusanun)**"), ["Rodimin Dental"])
        self.assertEqual(got("**Dr. Foo Bar at Zivafen Dental**"), ["Zivafen Dental"])

    def test_target_still_matched_in_two_answers(self):
        by = [(a["provider"], any(m.roster_name == TARGET for m in ms)) for a, ms in mentions()]
        self.assertEqual(sorted(p for p, hit in by if hit), ["claude", "gemini"])

    def test_register_matches_are_kept(self):
        self.assertEqual(sum(1 for m in distinct().values() if m.verified), 5)       # the target and 4 others


def nppes_json(*orgs):
    return json.dumps({"result_count": len(orgs), "results": list(orgs)})


PUKALON = {"number": 1234567890, "basic": {"organization_name": "PUKALON DENTAL GROUP PLLC"},
           "other_names": [{"type": "Doing Business As", "organization_name": "BRIGHT PUKALON SMILES"}],
           "addresses": [{"address_purpose": "MAILING", "address_1": "PO BOX 9", "city": "RALEIGH"},
                         {"address_purpose": "LOCATION", "address_1": "4711 NEVARON RD STE 200", "city": "RALEIGH",
                          "telephone_number": "919-555-0100"}]}


class _Resp:
    def __init__(self, text): self.b = text.encode()
    def read(self): return self.b
    def __enter__(self): return self
    def __exit__(self, *a): return False


def entries():
    return roster_mod.from_nppes("Dentist", "Raleigh", "NC", opener=lambda url, timeout=30: _Resp(nppes_json(PUKALON)))


class RegisterMatch(unittest.TestCase):
    def test_nppes_fills_other_names_and_address(self):
        (e,) = entries()
        self.assertEqual(e.other_names, ("Bright Pukalon Smiles",))
        self.assertEqual(e.address, "4711 NEVARON RD STE 200")

    def test_other_name_matches_the_primary_name(self):
        (e,) = entries()
        ms = find_mentions("* **Bright Pukalon Smiles** (North Raleigh)", [e], city="Raleigh, NC")
        self.assertEqual([m.roster_name for m in ms], [e.name])

    def test_address_matches_when_no_name_does(self):
        (e,) = entries()
        ms = find_mentions("* **Pukalon Family Care** — 4711 Nevaron Road, Suite 200", [e], city="Raleigh, NC")
        self.assertEqual([(m.raw, m.roster_name) for m in ms], [("Pukalon Family Care", e.name)])

    def test_other_address_does_not_match(self):
        (e,) = entries()
        ms = find_mentions("* **Pukalon Family Care** — 99 Other St", [e], city="Raleigh, NC")
        self.assertEqual([(m.raw, m.roster_name) for m in ms], [("Pukalon Family Care", None)])

    def test_strings_still_work(self):
        ms = find_mentions("* **Rodimin Dental**", ["Rodimin Dental LLC"], city="Raleigh, NC")
        self.assertEqual([m.roster_name for m in ms], ["Rodimin Dental LLC"])

    def test_csv_with_and_without_optional_columns(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "r.csv")
            open(p, "w", encoding="utf-8").write('name,other_names,address\nAlpha Dental,Beta Smiles;Gamma Care,12 Oak St\n')
            (e,) = roster_mod.from_csv(p)
            self.assertEqual((e.other_names, e.address), (("Beta Smiles", "Gamma Care"), "12 Oak St"))
            open(p, "w", encoding="utf-8").write("name\nAlpha Dental\n")
            (e,) = roster_mod.from_csv(p)
            self.assertEqual((e.name, e.other_names, e.address), ("Alpha Dental", (), ""))

    def test_headline_is_x_of_y_unique_others(self):
        res = result()
        others = other_businesses(res.records, TARGET)
        x = sum(1 for o in others if o[3])
        page = render(res, sample=True, anonymize=True, target_label=LABEL, run_note="x")
        self.assertIn(f"<b>{x} of {len(others)}</b><span>practices AI named that we confirmed exist</span>", page)
        kpis = page.split("<div class='kpis'>", 1)[1].split("</p>", 1)[0]
        self.assertNotRegex(kpis, r"\d+ / \d+")
        self.assertNotIn("names matched the official register", page)
        self.assertNotIn("not found", kpis)
        self.assertNotIn("may not exist", page)
        self.assertIn("Could not confirm; check these by hand", page)


class OneCount(unittest.TestCase):
    def test_kpi_findings_and_table_use_one_number(self):
        res = result()
        others = other_businesses(res.records, TARGET)
        n = len(others)
        self.assertEqual(n, len(distinct()) - 2)    # 49 before one name's short and long forms were merged (round-1 E)
        page = render(res, sample=True, run_note="x")
        self.assertIn(f"<b>{n}</b><span>other businesses named", page)
        self.assertIn(f"while {n} other businesses were named", page)
        self.assertIn(f"Top 6 of {n}", page)
        table = page.split("Who AI recommends instead</h2>", 1)[1].split("</table>", 1)[0]
        rows = re.findall(r"<tr><td>([^<]*?)(?: <span class='tag e'>[^<]*</span>)?</td><td><div class='bar'>", table)
        self.assertEqual(rows, [o[0] for o in others[:6]])

    def test_findings_name_the_first_three(self):
        res = result()
        n = len(other_businesses(res.records, TARGET))
        self.assertTrue(any(f"while {n} other businesses were named" in f.evidence for f in res.findings))
        self.assertTrue(all(f.evidence.startswith("Observed:") for f in res.findings))

    def test_definition(self):
        for label, answers, share, verified in other_businesses(result().records, TARGET):
            self.assertNotEqual(label, TARGET)
            self.assertAlmostEqual(share, answers / 13)    # 15 stored answers, 2 empty ones are not counted (C2)
            self.assertIsInstance(verified, bool)


if __name__ == "__main__":
    unittest.main()
