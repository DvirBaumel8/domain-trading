"""Bug 1 (2 Dec 2026): free check FREE-7341c0b5 (Polished Dentistry, St. Louis, MO) marked all 9 names
"not found in the official register". Fixtures below are the 9 names from that sample and real NPPES records. No network."""
import json, os, sys, unittest
import urllib.parse as up
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_free_check as tfc                      # sets up the temp store and the no-network guard
from aivis import names as names_mod
from aivis.niches import get_niche
from aivis.parse import match_name
server = tfc.server

STL_NINE = ["Ballas Dental Care", "Butler Hill Dental", "Crestwood Dental Group", "Emergency Dental of St. Louis",
            "Glam Smiles St. Louis", "Kirkwood Family Dental", "Lake Forest Dental", "St. Louis County Dental",
            "St. Louis Smile Center"]
CRESTWOOD = "Crestwood Dental Group Maxwell DMD PC"   # real NPPES record: city "ST LOUIS", MO, taxonomy Dentist


class Resp:
    def __init__(self, text): self.b = text.encode()
    def read(self): return self.b
    def __enter__(self): return self
    def __exit__(self, *a): return False


def nppes(names, city):
    res = [{"number": 1000 + i, "basic": {"organization_name": n},
            "addresses": [{"address_purpose": "LOCATION", "city": city, "telephone_number": ""}]} for i, n in enumerate(names)]
    return json.dumps({"result_count": len(res), "results": res})


class Matching(unittest.TestCase):
    def test_register_legal_name_with_owner_suffix_matches(self):
        self.assertEqual(match_name("Crestwood Dental Group", [CRESTWOOD], city="St. Louis, MO"), CRESTWOOD)

    def test_matcher_stays_strict(self):               # guards that must keep passing
        self.assertIsNone(match_name("Austin Dental Clinic", ["Austin Dental Associates"], city="Austin, TX"))
        self.assertIsNone(match_name("Lake Forest Dental", ["Lake Forest Pharmacy"], city="St. Louis, MO"))
        self.assertIsNone(match_name("Kirkwood Family Dental", ["Kirkwood Eye Associates LLC"], city="St. Louis, MO"))


class Wording(unittest.TestCase):
    def test_zero_of_nine_matched_is_never_called_not_found(self):
        s = names_mod.aggregate([[(n, False) for n in STL_NINE]], "Polished Dentistry", "St. Louis, MO", "ok")
        self.assertEqual((s["distinct"], s["matched_count"]), (9, 0))
        for row in s["names"]:
            self.assertNotIn("not found", row["match"].lower())
        self.assertIn("incomplete", s["register_note"].lower())


class RosterCitySpelling(tfc.Base):
    def test_register_is_searched_under_every_spelling_of_the_city(self):
        asked = []

        def op(url, timeout=8):
            city = up.parse_qs(up.urlsplit(url).query)["city"][0]
            asked.append(city)
            # NPPES files this practice under "ST LOUIS"; the typed "St. Louis" finds almost nothing.
            return Resp(nppes([CRESTWOOD], "St Louis") if city.lower().replace(".", "") == "st louis" else nppes([], city))
        server.ROSTER_OPENER = op
        reg, names = server.fetch_roster(get_niche("dentist"), "St. Louis, MO")
        self.assertEqual(reg, "ok")
        self.assertIn(CRESTWOOD, [e.name for e in names])
        self.assertTrue({"saint louis", "st louis"} <= {c.lower().replace(".", "") for c in asked}, asked)


class RosterEntries(tfc.Base):
    """CR-avc-c5-register-r2: the free check loads individuals and caches entries de-duplicated by name."""
    ORG = {"number": 1, "basic": {"organization_name": "SMITH FAMILY DENTISTRY PLLC"},
           "addresses": [{"address_purpose": "LOCATION", "address_1": "10 OAK ST", "city": "RALEIGH"}]}
    DOC = {"number": 2, "basic": {"first_name": "JANE", "last_name": "SMITH", "credential": "DDS"},
           "addresses": [{"address_purpose": "LOCATION", "address_1": "10 Oak Street", "city": "RALEIGH"}]}

    def fake(self, seen):
        def op(url, timeout=8):
            seen.append(url)
            return Resp(json.dumps({"results": [self.DOC] if "NPI-1" in url else [self.ORG]}))
        return op

    def test_free_check_roster_is_deduplicated_entries_with_practitioners(self):
        seen = []
        server.ROSTER_OPENER = self.fake(seen)
        reg, entries = server.fetch_roster(get_niche("dentist"), "Raleigh, NC")
        self.assertEqual(reg, "ok")
        self.assertTrue(any("NPI-1" in u for u in seen))
        self.assertEqual([e.name for e in entries], ["Smith Family Dentistry PLLC"])   # same org from every spelling, once
        self.assertEqual(entries[0].practitioners, ("Jane Smith",))
        again = server.fetch_roster(get_niche("dentist"), "Raleigh, NC")               # cached: no new request
        n = len(seen)
        self.assertEqual(again[1], entries)
        self.assertEqual(len(seen), n)

    def test_free_check_unavailable_fallback_unchanged(self):
        def boom(url, timeout=8):
            raise OSError("down")
        server.ROSTER_OPENER = boom
        self.assertEqual(server.fetch_roster(get_niche("dentist"), "Raleigh, NC"), ("unavailable", []))


if __name__ == "__main__":
    unittest.main()
