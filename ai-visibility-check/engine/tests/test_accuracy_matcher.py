"""R1 accuracy audit, part 1: the deterministic matcher against the fixture tables (fixtures/accuracy/*.json) and the bars
of the CR. Offline."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from test_accuracy_plan import NoNetworkMixin, load
from aivis.accuracy import matcher as M

RIGHT, DIFFERS, NOT_STATED, CNT = M.RIGHT, M.DIFFERS, M.NOT_STATED, M.COULD_NOT_TELL
SIZES = {}
MEASURED = {}


def co_uk(s):
    return s.replace("EXAMPLE_CO_UK", "example.co.uk").replace("OTHER_CO_UK", "other.co.uk") if isinstance(s, str) else s


def run(table, fn):
    rows = load(table + ".json")
    SIZES[table] = len(rows)
    out = []
    for r in rows:
        c = fn(r)
        out.append((r, c))
        if c.status == DIFFERS:
            assert c.quote.strip(), ("a Differs without a quote", r)
    return out


def rates(results):
    ok = sum(c.status == r["expected"] for r, c in results)
    right_rows = [(r, c) for r, c in results if r["expected"] == RIGHT]
    false_differs = sum(c.status == DIFFERS for r, c in right_rows)
    uncertain_as_differs = sum(c.status == DIFFERS for r, c in results if r["expected"] in (CNT, NOT_STATED))
    return ok / len(results), false_differs / max(1, len(right_rows)), uncertain_as_differs


class Tables(NoNetworkMixin, unittest.TestCase):
    def check(self, name, fn, bar):
        res = run(name, fn)
        acc, false_differs, uncertain = rates(res)
        MEASURED[name] = (len(res), acc, false_differs)
        wrong = [(r, c.status) for r, c in res if c.status != r["expected"]]
        self.assertGreaterEqual(acc, bar, wrong)
        self.assertLessEqual(false_differs, 0.02, wrong)
        self.assertEqual(uncertain, 0, "an uncertain row was marked Differs")
        return res

    def test_phone_25_rows_100_percent(self):
        res = self.check("phone", lambda r: M.match_phone(r["typed"], r["said"]), 1.0)
        self.assertEqual(len(res), 25)

    def test_website_20_rows_100_percent(self):
        res = self.check("website", lambda r: M.match_website(co_uk(r["typed"]), co_uk(r["said"])), 1.0)
        self.assertEqual(len(res), 20)

    def test_address_25_rows_at_least_95_percent(self):
        res = self.check("address", lambda r: M.match_address(r["typed_street"], r["typed_city"], r["typed_zip"], r["said"]), 0.95)
        self.assertEqual(len(res), 25)
        for r, c in res:        # the suite / ZIP note is part of the contract
            if r["expected"] == RIGHT:
                self.assertEqual(c.note, r["note"], r)

    def test_hours_40_rows_at_least_95_percent(self):
        res = self.check("hours", lambda r: M.match_hours(r["typed"], r["said"]), 0.95)
        self.assertEqual(len(res), 40)

    def test_services_6_rows_never_differs(self):
        res = run("services", lambda r: M.match_service(r["typed"], r["said"]))
        self.assertEqual(len(res), 6)
        for r, c in res:
            self.assertEqual(c.status, r["expected"], r)
            self.assertNotEqual(c.status, DIFFERS)
        for said in ("we do not offer root canal", "", "none", ["Crowns", "Veneers"], "root canals"):
            self.assertIn(M.match_service("root canal", said).status, (RIGHT, NOT_STATED))

    def test_differs_needs_a_quote(self):
        with self.assertRaises(ValueError):
            M.Cell(DIFFERS, "x", "", "")
        with self.assertRaises(ValueError):
            M.Cell(DIFFERS, "x", "", "   ")
        with self.assertRaises(ValueError):
            M.Cell("WRONG")
        self.assertEqual(M.Cell(DIFFERS, "x", "", "x").status, DIFFERS)

    def test_phone_extra_rules(self):
        self.assertEqual(M.match_phone("512-555-0142", "(512) 555-0142 and (512) 555-0142 ext 9").status, RIGHT)
        self.assertEqual(M.match_phone("512-555-0142", "(512) 555-0142 or 512-555-0143").status, CNT)
        self.assertEqual(M.match_phone("512-555-0142", "email me at owner@example.test").status, NOT_STATED)

    def test_website_extra_rules(self):
        self.assertEqual(M.registrable("shop.example.co.uk"), "example.co.uk")
        self.assertEqual(M.registrable("a.b.example.com"), "example.com")
        self.assertEqual(M.registrable("www.example.com.au"), "example.com.au")
        self.assertEqual(M.match_website("https://www.example.com", "mail owner@example.test").status, NOT_STATED)

    def test_open_check_reconciliation_all_sixteen_combinations(self):
        mk = {RIGHT: M.Cell(RIGHT, "9-5", "", "9-5"), DIFFERS: M.Cell(DIFFERS, "8-5", "", "8-5"),
              NOT_STATED: M.Cell(NOT_STATED, ""), CNT: M.Cell(CNT, "by appointment", "", "by appointment")}
        want = {(RIGHT, RIGHT): RIGHT, (DIFFERS, DIFFERS): DIFFERS, (RIGHT, DIFFERS): CNT, (DIFFERS, RIGHT): CNT,
                (NOT_STATED, NOT_STATED): NOT_STATED, (RIGHT, NOT_STATED): RIGHT, (NOT_STATED, RIGHT): RIGHT,
                (DIFFERS, NOT_STATED): DIFFERS, (NOT_STATED, DIFFERS): DIFFERS}
        for a in mk:
            for b in mk:
                got = M.reconcile_open_check(mk[a], mk[b])
                exp = want.get((a, b), CNT)
                self.assertEqual(got.status, exp, (a, b))
                if got.status == DIFFERS:
                    self.assertTrue(got.quote)
        both = M.reconcile_open_check(mk[RIGHT], mk[DIFFERS])
        self.assertIn("9-5", both.quote)
        self.assertIn("8-5", both.quote)
        self.assertEqual(both.note, "answers disagree")


class Bars(NoNetworkMixin, unittest.TestCase):
    def test_zero_differs_without_quote_over_every_table(self):
        for name, fn in (("phone", lambda r: M.match_phone(r["typed"], r["said"])),
                         ("hours", lambda r: M.match_hours(r["typed"], r["said"])),
                         ("website", lambda r: M.match_website(co_uk(r["typed"]), co_uk(r["said"]))),
                         ("address", lambda r: M.match_address(r["typed_street"], r["typed_city"], r["typed_zip"], r["said"]))):
            for r, c in run(name, fn):
                if c.status == DIFFERS:
                    self.assertTrue(c.quote.strip(), (name, r))

    def test_table_sizes(self):
        run("phone", lambda r: M.match_phone(r["typed"], r["said"]))
        self.assertEqual(len(load("hours.json")), 40)
        self.assertEqual(len(load("services.json")), 6)


if __name__ == "__main__":
    unittest.main()
