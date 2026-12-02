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
        self.assertIn(CRESTWOOD, names)
        self.assertTrue({"saint louis", "st louis"} <= {c.lower().replace(".", "") for c in asked}, asked)


if __name__ == "__main__":
    unittest.main()
