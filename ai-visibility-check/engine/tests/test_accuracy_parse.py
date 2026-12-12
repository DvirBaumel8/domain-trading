"""R1 accuracy audit, part 1: the FACTS block, the entity check and citations. Offline."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from test_accuracy_plan import NoNetworkMixin, make
from aivis.accuracy import matcher as M
from aivis.accuracy import texts
from aivis.accuracy.parse import clean_citations, parse_answer, split_answer
from aivis.accuracy.plan import build_plan
from aivis.accuracy.score import cells_for_answer

NAME, CITY = "Maple Leaf Dental", "Austin"


def block(business="Maple Leaf Dental", city="Austin, TX", extra=""):
    return f"Some prose.\nFACTS\nbusiness: {business}\ncity: {city}\n{extra}"


class FactsBlock(NoNetworkMixin, unittest.TestCase):
    def test_every_letter_case(self):
        for head in ("FACTS", "facts", "Facts", "**FACTS**", "FACTS:", "  fAcTs  ", "### Facts"):
            for label in ("phone", "PHONE", "Phone"):
                prose, facts, has = split_answer(f"Hello there.\n{head}\n{label}: (512) 555-0142\nbusiness: X")
                self.assertTrue(has, head)
                self.assertEqual(facts["phone"], "(512) 555-0142")
                self.assertEqual(prose, "Hello there.")

    def test_none_unknown_na_are_not_stated(self):
        _, facts, _ = split_answer("x\nFACTS\nphone: none\naddress: Unknown\nhours_mon: N/A\nwebsite:\nhours_tue: 9-5")
        self.assertEqual(facts, {"hours_tue": "9-5"})

    def test_no_block(self):
        prose, facts, has = split_answer("Just a sentence with FACTS in it, not alone.\nphone: 1")
        self.assertFalse(has)
        self.assertEqual(facts, {})
        self.assertIn("phone: 1", prose)

    def test_no_block_falls_back_to_phone_and_website_only(self):
        f = make()
        q1, q4 = build_plan(f, "ORD-1")[0], build_plan(f, "ORD-1")[3]
        p1 = parse_answer("Maple Leaf Dental in Austin is at 123 Main Street, call (512) 555-0142.", [], f.business_name, f.city_name)
        self.assertFalse(p1.has_block)
        c = cells_for_answer(f, q1, p1)
        self.assertEqual(c["phone"].status, M.RIGHT)
        self.assertEqual(c["address"].status, M.COULD_NOT_TELL)
        p4 = parse_answer("Maple Leaf Dental: www.example.com. They offer teeth cleaning.", [], f.business_name, f.city_name)
        c4 = cells_for_answer(f, q4, p4)
        self.assertEqual(c4["website"].status, M.RIGHT)
        for k in ("service_1", "service_2", "service_3"):
            self.assertEqual(c4[k].status, M.COULD_NOT_TELL)

    def test_low_parse_confidence_never_differs(self):
        f = make()
        q1 = build_plan(f, "ORD-1")[0]
        p = parse_answer("Maple Leaf Dental in Austin: call (512) 555-0199.", [], f.business_name, f.city_name)
        c = cells_for_answer(f, q1, p)
        self.assertEqual(c["phone"].status, M.COULD_NOT_TELL)
        self.assertNotIn(M.DIFFERS, [x.status for x in c.values()])
        self.assertFalse(p.sure)

    def test_prose_is_escaped_for_display(self):
        p = parse_answer("Maple Leaf Dental <script>x</script>\nFACTS\nbusiness: Maple Leaf Dental", [], NAME, CITY)
        self.assertNotIn("<script>", p.prose_html)
        self.assertIn("&lt;script&gt;", p.prose_html)


ENTITY = [   # (case, answer text, expected entity_ok)
    ("same name", block(), True),
    ("LLC variant", block("Maple Leaf Dental LLC"), True),
    ("Inc variant", block("Maple Leaf Dental, Inc."), True),
    ("lower case", block("maple leaf dental"), True),
    ("leading The", block("The Maple Leaf Dental"), True),
    ("longer name, same words", block("Maple Leaf Dentistry"), True),
    ("two of three words", block("Maple Leaf"), True),
    ("different tail", block("Maple Dental Group"), True),
    ("one shared word", block("Leaf Auto Repair"), False),
    ("other street, one word", block("Oak Street Dental"), False),
    ("a person's name", block("John Carter"), False),
    ("a doctor's name", block("Dr. Susan Whitfield"), False),
    ("different city", block(city="Dallas, TX"), False),
    ("city spelled with the state name", block(city="Austin, Texas"), True),
    ("another city, same state", block(city="Round Rock, TX"), False),
    ("block without business line, prose names it", "Maple Leaf Dental is in Austin.\nFACTS\ncity: Austin, TX\nphone: none", True),
    ("no block, prose names it", "Maple Leaf Dental is a dentist in Austin and is open on weekdays.", True),
    ("no block, other business", "Sunrise Bakery is at 9 Baker Road and opens early.", False),
    ("business none, prose names it", "Maple Leaf Dental, Austin.\nFACTS\nbusiness: none\ncity: Austin, TX", True),
    ("business none, prose other", "Sunrise Bakery, Austin.\nFACTS\nbusiness: none\ncity: Austin, TX", False),
]


class EntityCheck(NoNetworkMixin, unittest.TestCase):
    def test_table_of_20(self):
        self.assertEqual(len(ENTITY), 20)
        for case, text, ok in ENTITY:
            self.assertEqual(parse_answer(text, [], NAME, CITY).entity_ok, ok, case)

    def test_failed_entity_check_makes_every_cell_could_not_tell_and_keeps_the_quote(self):
        f = make()
        plan = build_plan(f, "ORD-1")
        p = parse_answer("Sunrise Bakery, 9 Baker Road.\nFACTS\nbusiness: Sunrise Bakery\ncity: Austin, TX\nphone: (512) 555-0188\n"
                         "address: 9 Baker Road, Austin, TX", [], f.business_name, f.city_name)
        cells = cells_for_answer(f, plan[0], p)
        self.assertEqual({c.status for c in cells.values()}, {M.COULD_NOT_TELL})
        for c in cells.values():
            self.assertEqual(c.note, texts.NOTE_OTHER_BUSINESS)
            self.assertIn("Sunrise Bakery", c.quote)

    def test_no_answer_is_could_not_tell_not_not_stated(self):
        f = make()
        for q in build_plan(f, "ORD-1"):
            for c in cells_for_answer(f, q, None).values():
                self.assertEqual((c.status, c.note), (M.COULD_NOT_TELL, texts.NOTE_NO_ANSWER))


class Citations(NoNetworkMixin, unittest.TestCase):
    def test_only_http_and_https(self):
        urls = ["javascript:alert(1)", "data:text/html,x", "ftp://example.com/f", "file:///etc/passwd", "//example.com/x",
                "https://www.example.com/a", "http://example.com/b", "HTTPS://EXAMPLE.COM/C", "", None, "https://exa mple.com"]
        self.assertEqual(clean_citations(urls), ["https://www.example.com/a", "http://example.com/b", "HTTPS://EXAMPLE.COM/C"])

    def test_at_most_eight_and_deduplicated(self):
        urls = [f"https://www.example.com/{i}" for i in range(20)]
        self.assertEqual(len(clean_citations(urls)), 8)
        self.assertEqual(clean_citations(["https://example.com/a"] * 5 + ["https://example.com/b"]),
                         ["https://example.com/a", "https://example.com/b"])
        self.assertEqual(len(clean_citations(urls + urls)), 8)


if __name__ == "__main__":
    unittest.main()
