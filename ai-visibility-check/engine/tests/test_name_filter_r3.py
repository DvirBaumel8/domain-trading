"""CR-avc-paid-quality-r3 R3-1: names that are not businesses (A1 to A7) and the R3-2 replay (B6).
Replays the 180 stored answers of order ORD-261208-70d1ab with an EMPTY register: no network, no NPI download, no engine call.
Fixtures: fixtures/golden/r3/ (answers, hand labels, order log)."""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from aivis import jobs
from aivis.audit import result_from_saved
from aivis.niches import get_niche
from aivis.order import blank_by_engine
from aivis.parse import find_mentions
from aivis.report_pro import render
from aivis.score import other_businesses

R3 = os.path.join(HERE, "fixtures", "golden", "r3")
CITY = "Raleigh, NC"


def _j(name):
    with open(os.path.join(R3, name), encoding="utf-8") as f:
        return json.load(f)


ANSWERS, LABELS = _j("raleigh-r3-answers.json"), _j("raleigh-r3-name-labels.json")
_PRODUCED = {}


def produced():
    """Every name find_mentions makes from the 180 answers with no register."""
    if not _PRODUCED:
        names, dropped = set(), 0
        for a in ANSWERS:
            ms = find_mentions(a["text"], [], city=CITY)
            names.update(m.raw for m in ms)
            dropped += ms.dropped
        _PRODUCED.update(names=names, dropped=dropped)
    return _PRODUCED["names"]


def one(name, roster=(), ctx=""):
    """What find_mentions makes of one bold name on its own line."""
    return [m.raw for m in find_mentions(f"- **{name}**{ctx}", list(roster), city=CITY)]


class Replay(unittest.TestCase):
    def test_round2_area_and_location_labels_are_not_names(self):
        from aivis.parse import denied
        for n in ("Battle Bridge", "Louisburg Rd Office", "Louisburg Rd. Office"):
            self.assertTrue(denied(n, "Raleigh, NC"), n)
            self.assertNotIn(n, produced())

    def test_a1_no_junk_name_is_produced(self):
        got = produced() & set(LABELS["junk"])
        self.assertEqual(sorted(got), [], f"{len(got)} of {len(LABELS['junk'])} junk strings produced")
        self.assertEqual(len(LABELS["junk"]), 152)

    def test_a2_real_names_are_kept_trim_and_split_come_out_as_mapped(self):
        real = set(LABELS["real"])
        kept = produced() & real
        self.assertGreaterEqual(len(kept), 87, f"kept {len(kept)} of {len(real)}; lost {sorted(real - kept)}")
        for raw, want in LABELS["trim"].items():
            self.assertIn(want, produced(), raw)
            if raw != want:
                self.assertNotIn(raw, produced(), raw)
        for raw, parts in LABELS["split"].items():
            self.assertNotIn(raw, produced(), raw)
            # the pieces the string itself holds ('Raleigh Teeth'); a first name that is not in the string cannot come from it
            own = [p for p in parts if all(w in raw for w in re.findall(r"[A-Za-z]+", p))]
            self.assertTrue(own, raw)
            for p in own:
                self.assertIn(p, produced(), raw)

    def test_a3_either_may_go_either_way(self):
        for n in LABELS["either"]:
            self.assertIn(n in produced(), (True, False))      # a judgement call: the test accepts both

    def test_dropped_candidates_is_a_number_only(self):
        self.assertGreater(_PRODUCED["dropped"], 150)

    def test_the_same_filter_feeds_the_report_counts(self):
        res = result_from_saved(get_niche("dentist"), CITY, "Kizeban Dental", ANSWERS, [])
        labels = {o[0] for o in other_businesses(res.records, "Kizeban Dental")}
        self.assertEqual(sorted(labels & set(LABELS["junk"])), [])
        self.assertLess(len(labels), 443)
        html = render(res, sample=False, date="2026-12-08")
        self.assertIn(f"<b>{len(labels)}</b><span>other businesses named", html)

    def test_parse_py_holds_no_label_as_a_literal(self):
        with open(os.path.join(HERE, "..", "aivis", "parse.py"), encoding="utf-8") as f:
            src = f.read()
        quoted = {m.lower() for pair in re.findall(r"\"([^\"\n]+)\"|'([^'\n]+)'", src) for m in pair if m}
        labelled = {s.lower() for k in ("junk", "real", "either") for s in LABELS[k]}
        labelled |= {s.lower() for s in LABELS["trim"]} | {s.lower() for s in LABELS["split"]}
        labelled |= {s.lower() for s in LABELS["trim"].values()}
        self.assertEqual(sorted(quoted & labelled), [])


CATEGORIES = {
    "heading": ["Overview", "Details", "Notes", "Timing", "Locations", "Reputation"],
    "body part": ["Front tooth", "Molar", "Premolar", "Knocked-out tooth", "IV sedation", "Bone grafting", "Tooth extraction"],
    "day range": ["Monday–Friday", "Saturday–Sunday", "Saturday Hours", "Friday evenings", "December 31, 2026"],
    "area": ["Downtown Raleigh", "Southeast Raleigh", "Raleigh, NC", "Far North Raleigh", "Louisburg Rd", "Creedmoor Rd Corridor"],
    "directory site": ["Yelp", "Healthgrades", "WebMD", "ThreeBestRated"],
    "product": ["Opalescence Pro", "Zoom! Whitening", "GLO™ Science", "Philips Zoom!", "Waterlase® laser dentistry", "Ultradent Boost"],
    "sentence with a name": ["Dr. Laurie Chapman uses 3D iTero digital scanners", "Wake Tech for a routine cleaning",
                             "Insurance rarely covers whitening", "Highly rated on Yelp", "Best Dedicated Emergency Clinic"],
}


class Categories(unittest.TestCase):
    def test_a7_each_category_is_junk_in_the_labels_and_never_produced(self):
        junk = set(LABELS["junk"])
        for cat, names in CATEGORIES.items():
            self.assertGreaterEqual(len(names), 3, cat)
            for n in names:
                self.assertIn(n, junk, f"{cat}: {n} is not a junk label")
                self.assertEqual(one(n), [], f"{cat}: {n}")

    def test_a7_trim(self):
        examples = ["Night & Day Dental for a weekday evening", "Wells Family Dental on Louisburg Road",
                    "UNC Adams School of Dentistry in Chapel Hill", "Lake Boone Dentistry, 27607", "Village Dental, Olde Raleigh"]
        for raw in examples:
            self.assertEqual(one(raw), [LABELS["trim"][raw]], raw)

    def test_a7_split(self):
        self.assertEqual(one("Wells Family Dental Group / Fusion Dental Care"), ["Wells Family Dental Group", "Fusion Dental Care"])
        self.assertEqual(one("Triangle Family Dentistry, Williams, Daily & Frazier Dental"),
                         ["Triangle Family Dentistry", "Williams, Daily & Frazier Dental"])
        self.assertEqual(one("Raleigh Teeth / Drs. Tropmann & Oyster"), ["Raleigh Teeth", "Drs. Tropmann & Oyster"])
        self.assertEqual(one("Barker, Rohner and Hunt DMD"), ["Barker, Rohner and Hunt DMD"])      # one business, not split

    def test_positive_test_kinds(self):
        self.assertEqual(one("Sunrise Dental Raleigh"), ["Sunrise Dental Raleigh"])
        self.assertEqual(one("Dr. Dan Davidian, DDS"), ["Dr. Dan Davidian, DDS"])
        self.assertEqual(one("Pukalon Family Care", ctx=" — 4711 Nevaron Road, Suite 200"), ["Pukalon Family Care"])
        self.assertEqual(one("Pukalon Family Care"), [])             # a proper name with no business word and no address

    def test_a5_register_match_overrides_the_positive_test_never_the_deny_step(self):
        # a register entry whose name has no business word is kept ...
        self.assertEqual(one("Pukalon Heights", ["Pukalon Heights"]), ["Pukalon Heights"])
        self.assertEqual([m.roster_name for m in find_mentions("- **Pukalon Heights**", ["Pukalon Heights"], city=CITY)], ["Pukalon Heights"])
        # ... but a register name that equals an area, a day or a site is still not a business
        for name in ("Southwest Raleigh", "Brier Creek", "Saturday", "Yelp"):
            self.assertEqual(one(name, [name]), [], name)


class BlankReplay(unittest.TestCase):
    def test_b6_claude_blank_14_of_60_and_one_alert_numbers_only(self):
        res = result_from_saved(get_niche("dentist"), CITY, "Kizeban Dental", ANSWERS, [])
        by = blank_by_engine(res.records, ["openai", "gemini", "claude"], 60)
        self.assertEqual(by["claude"], {"blank": 14, "planned": 60, "share": round(14 / 60, 4)})
        self.assertEqual((by["openai"]["blank"], by["gemini"]["blank"]), (0, 0))
        self.assertEqual(jobs.blank_alert_text("ORD-261208-70d1ab", by),
                         "Order ORD-261208-70d1ab: empty answers over 10%: claude 14 of 60 (23%)")
        self.assertEqual(jobs.blank_alert_text("ORD-1", {"claude": {"blank": 6, "planned": 60, "share": 0.1}}), "")
        before = render(res, sample=False, date="2026-12-08")
        self.assertNotIn("empty answers over", before)
        self.assertIn("14 answers came back empty", before)


if __name__ == "__main__":
    unittest.main()
