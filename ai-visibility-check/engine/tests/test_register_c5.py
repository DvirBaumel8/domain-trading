"""CR-avc-c5-register-2026-12-04: headline X of Y (unique other practices, target excluded), the unconfirmed list,
practitioner matching. No network, no engine calls (NPPES is a mocked opener)."""
import json, os, re, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from aivis import roster as roster_mod
from aivis.audit import result_from_saved
from aivis.niches import get_niche
from aivis.parse import find_mentions
from aivis.reasons import Finding
from aivis.report_pro import render
from aivis.score import other_businesses

from test_sample_fixes import CITY, LABEL, RUN, TARGET, result, ROSTER as FIX_ROSTER

HOME = "Home Dental Co"
CONFIRMED = ["Alpha Smiles", "Beta Dental Care"]
UNCONFIRMED = ["Gamma Grin Studio", "Delta Tooth House", "Epsilon Bite Works"]
SMALL_ROSTER = [HOME] + CONFIRMED


def small():
    answers = [
        {"provider": "claude", "mode": "web-search", "model": "m", "prompt": "q1", "intent": "best",
         "text": f"1. **{HOME}**\n2. **Alpha Smiles**\n3. **Gamma Grin Studio**\n4. **Delta Tooth House**"},
        {"provider": "claude", "mode": "web-search", "model": "m", "prompt": "q2", "intent": "best",
         "text": "1. **Beta Dental Care**\n2. **Epsilon Bite Works**\n3. **Gamma Grin Studio**\n4. **Alpha Smiles**"},
    ]
    return result_from_saved(get_niche("dentist"), "Raleigh, NC", HOME, answers, SMALL_ROSTER)


def kpi_row(page):
    return page.split("<div class='kpis'>", 1)[1].split("</p>", 1)[0]


def unconfirmed_list(page):
    # a paid report says "check these yourself"; the public sample (sample=True) "check these by hand"
    box = re.split(r"Could not confirm; check these (?:yourself|by hand)</h2>", page, maxsplit=1)[1].split("</details>", 1)[0]
    return re.findall(r"<span class='chip'>(.*?)</span>", box)


class Headline(unittest.TestCase):
    def test_small_set_x_of_y_and_exact_list(self):
        res = small()
        page = render(res)
        self.assertIn("<b>2 of 5</b><span>practices AI named that we confirmed exist</span>", page)
        lst = unconfirmed_list(page)
        self.assertEqual(sorted(lst), sorted(UNCONFIRMED))
        self.assertNotIn(HOME, lst)
        self.assertEqual(2 + len(lst), 5)
        self.assertEqual(len(other_businesses(res.records, HOME)), 5)

    def test_the_register_line_sits_next_to_the_kpi_only_with_a_register(self):
        from aivis.report_parts import CONFIRMED_NOTE
        self.assertEqual(CONFIRMED_NOTE, "Matched in the official register under the name AI used. A name not matched is often "
                                         "a trade name, another legal name or another town, so it may still be a real business.")
        page = render(small())
        self.assertEqual(page.count(CONFIRMED_NOTE), 1)
        kpi = page.index("<b>2 of 5</b><span>practices AI named that we confirmed exist</span>")
        self.assertLess(kpi, page.index(CONFIRMED_NOTE))
        self.assertLess(page.index(CONFIRMED_NOTE), page.index("Engines:"))
        res = small()
        res.has_register = False
        self.assertNotIn(CONFIRMED_NOTE, render(res))

    def test_target_is_in_neither_count_nor_list(self):
        page = render(small())
        self.assertNotIn(f"<li>{HOME}</li>", page)
        self.assertIn("<b>5</b><span>other businesses named", page)

    def test_no_mention_fractions_in_the_kpi_row(self):
        row = kpi_row(render(small()))
        self.assertNotRegex(row, r"\d+ / \d+")
        self.assertNotIn("not found", row)
        self.assertNotIn("names checked", row)

    def test_all_confirmed_has_no_list(self):
        ans = [{"provider": "claude", "mode": "web-search", "model": "m", "prompt": "q", "intent": "best",
                "text": f"1. **{HOME}**\n2. **Alpha Smiles**"}]
        page = render(result_from_saved(get_niche("dentist"), "Raleigh, NC", HOME, ans, SMALL_ROSTER))
        self.assertIn("<b>1 of 1</b>", page)
        self.assertNotIn("Could not confirm", page)

    def test_fixture_x_plus_unconfirmed_is_y_and_all_listed(self):
        res = result()
        others = other_businesses(res.records, TARGET)
        x = sum(1 for o in others if o[3])
        page = render(res, sample=True, run_note="x")
        self.assertIn(f"<b>{x} of {len(others)}</b>", page)
        lst = unconfirmed_list(page)
        self.assertEqual(sorted(lst), sorted(__import__("html").escape(o[0]) for o in others if not o[3]))
        self.assertEqual(x + len(lst), len(others))
        self.assertNotIn(f"<span class='chip'>{TARGET}</span>", page)
        self.assertEqual((x, len(others)), (4, 48))      # baseline on the name-only fixture (49 before round-1 E merged two forms of one name)

    def test_non_anonymised_list_has_real_names(self):
        self.assertIn("<span class='chip'>Gamma Grin Studio</span>", render(small()))


class Anonymised(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raleigh_page = render(result(), sample=True, anonymize=True, target_label=LABEL, run_note="x")

    def test_list_uses_aliases_and_no_real_name(self):
        page = self.raleigh_page
        lst = unconfirmed_list(page)
        self.assertTrue(lst)
        self.assertTrue(all(re.fullmatch(r"Practice [A-Z]+", n) for n in lst), lst)
        low = page.lower()
        for o in other_businesses(result().records, TARGET):
            if len(re.sub(r"[^A-Za-z]", "", o[0])) >= 4:
                self.assertNotIn(o[0].lower(), low)

    def test_small_set_anonymised(self):
        page = render(small(), anonymize=True, target_label="The target")
        for n in CONFIRMED + UNCONFIRMED:
            self.assertNotIn(n.lower(), page.lower())
        self.assertEqual(len(unconfirmed_list(page)), 3)

    def test_leak_guard_still_raises(self):
        res = small()
        res.findings.append(Finding("r", "f", "see Gamma Grin Studios", "hygiene", "low"))   # name glued to a letter
        with self.assertRaises(ValueError):
            render(res, anonymize=True, target_label="The target")


class _Resp:
    def __init__(self, text): self.b = text.encode()
    def read(self): return self.b
    def __enter__(self): return self
    def __exit__(self, *a): return False


ORG = {"number": 111, "basic": {"organization_name": "SMITH FAMILY DENTISTRY PLLC"},
       "addresses": [{"address_purpose": "LOCATION", "address_1": "10 OAK ST STE 4", "city": "RALEIGH"}]}
DOC = {"number": 222, "basic": {"first_name": "JANE", "last_name": "SMITH", "credential": "D.D.S."},
       "addresses": [{"address_purpose": "LOCATION", "address_1": "10 Oak Street", "city": "RALEIGH"}]}
SOLO = {"number": 333, "basic": {"first_name": "OMAR", "last_name": "LEE", "credential": "DMD"},
        "addresses": [{"address_purpose": "LOCATION", "address_1": "77 ELM AVE", "city": "RALEIGH"}]}


def opener(seen=None):
    def op(url, timeout=30):
        if seen is not None:
            seen.append(url)
        people = "NPI-1" in url
        return _Resp(json.dumps({"results": [DOC, SOLO] if people else [ORG]}))
    return op


class Practitioners(unittest.TestCase):
    def load(self, **kw):
        return roster_mod.from_nppes("Dentist", "Raleigh", "NC", opener=opener(), **kw)

    def test_default_is_organisations_only(self):
        seen = []
        roster_mod.from_nppes("Dentist", "Raleigh", "NC", opener=opener(seen))
        self.assertEqual(len(seen), 1)
        self.assertIn("NPI-2", seen[0])

    def test_npi1_is_stored_with_name_credential_address(self):
        org, solo = self.load(individuals=True)
        self.assertEqual(org.practitioners, ("Jane Smith",))      # same address as the practice
        self.assertEqual((solo.name, solo.credential, solo.address, solo.kind),
                         ("Omar Lee", "DMD", "77 ELM AVE", "individual"))

    def test_dr_name_confirms_the_practice(self):
        entries = self.load(individuals=True)
        ms = find_mentions("1. **Dr. Jane Smith**\n2. **Omar Lee, DMD**", entries, city="Raleigh, NC")
        self.assertEqual([m.roster_name for m in ms], ["Smith Family Dentistry PLLC", "Omar Lee"])
        ms = find_mentions("* **Jane Smith, DDS**", entries, city="Raleigh, NC")
        self.assertEqual([m.roster_name for m in ms], ["Smith Family Dentistry PLLC"])

    def test_practitioner_and_practice_count_once(self):
        entries = self.load(individuals=True)
        ans = [{"provider": "p", "mode": "m", "model": "", "prompt": "q", "intent": "i",
                "text": "1. **Dr. Jane Smith**"},
               {"provider": "p", "mode": "m", "model": "", "prompt": "q", "intent": "i",
                "text": "1. **Smith Family Dentistry**"}]
        res = result_from_saved(get_niche("dentist"), "Raleigh, NC", "Someone Else Dental", ans, entries)
        self.assertEqual(len(other_businesses(res.records, "Someone Else Dental")), 1)

    def test_alias_and_address_still_match(self):
        entries = self.load(individuals=True)
        ms = find_mentions("* **Oak Street Smiles** (4.9) 10 Oak Street, Suite 4", entries, city="Raleigh, NC")
        self.assertEqual([m.roster_name for m in ms], ["Smith Family Dentistry PLLC"])

    def test_unknown_person_is_not_confirmed(self):
        entries = self.load(individuals=True)
        ms = find_mentions("* **Dr. John Nobody**", entries, city="Raleigh, NC")
        self.assertEqual([m.roster_name for m in ms], [None])

    def test_csv_practitioner_other_names_address_columns(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "r.csv")
            open(p, "w", encoding="utf-8").write(
                "name,other_names,address,practitioners\nAlpha Dental,Beta Smiles,12 Oak St,Jane Smith;Omar Lee\n")
            (e,) = roster_mod.from_csv(p)
            self.assertEqual((e.other_names, e.address, e.practitioners),
                             (("Beta Smiles",), "12 Oak St", ("Jane Smith", "Omar Lee")))
            ms = find_mentions("* **Dr. Omar Lee**", [e], city="Raleigh, NC")
            self.assertEqual([m.roster_name for m in ms], ["Alpha Dental"])

    def test_fixture_x_is_unchanged_without_practitioners(self):
        # the fixture roster is a name column only, so practitioner matching cannot change X there
        res = result_from_saved(get_niche("dentist"), CITY, TARGET, RUN["answers"], FIX_ROSTER)
        others = other_businesses(res.records, TARGET)
        self.assertEqual(sum(1 for o in others if o[3]), 4)


if __name__ == "__main__":
    unittest.main()
