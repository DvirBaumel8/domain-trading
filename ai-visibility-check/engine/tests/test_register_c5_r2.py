"""CR-avc-c5-register-r2-2026-12-04: every roster caller passes full RosterEntry objects and loads individuals
(NPPES NPI-1). Mocked opener only: no network, no engine calls."""
import json, os, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

from aivis import __main__ as cli
from aivis import jobs
from aivis.order import OrderError
from aivis.parse import find_mentions
from aivis.roster import RosterEntry
from test_register_c5 import opener

CITY = "Raleigh, NC"


class _Stop(Exception):
    pass


def _urlopen(seen):
    op = opener(seen)
    return lambda url, timeout=30, **k: op(url, timeout)


def _assert_full(tc, entries):
    tc.assertTrue(entries and all(isinstance(e, RosterEntry) for e in entries))
    tc.assertEqual(sorted(e.name for e in entries), ["Omar Lee", "Smith Family Dentistry PLLC"])
    org = next(e for e in entries if e.kind != "individual")
    tc.assertEqual(org.practitioners, ("Jane Smith",))
    ms = find_mentions("1. **Dr. Jane Smith**\n2. **Omar Lee, DMD**", entries, city=CITY)
    tc.assertEqual([m.roster_name for m in ms], ["Smith Family Dentistry PLLC", "Omar Lee"])


class Cli(unittest.TestCase):
    def args(self, **kw):
        import argparse
        return argparse.Namespace(**{**dict(roster="nppes", roster_limit=100, city=CITY, niche="dentist"), **kw})

    def test_roster_nppes_returns_entries_with_individuals(self):
        seen = []
        with mock.patch("urllib.request.urlopen", _urlopen(seen)):
            entries = cli._roster(self.args(), cli.get_niche("dentist"))
        _assert_full(self, entries)
        self.assertTrue(any("NPI-1" in u for u in seen))

    def test_roster_csv_returns_entries_with_aliases_and_practitioners(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "r.csv")
            open(p, "w", encoding="utf-8").write(
                "name,other_names,address,practitioners\nAlpha Dental,Beta Smiles,12 Oak St,Jane Smith\n")
            (e,) = cli._roster(self.args(roster=p), cli.get_niche("dentist"))
        self.assertIsInstance(e, RosterEntry)
        self.assertEqual((e.other_names, e.practitioners), (("Beta Smiles",), ("Jane Smith",)))

    def test_cmd_sample_passes_entries(self):
        with tempfile.TemporaryDirectory() as d:
            r, ans = os.path.join(d, "r.csv"), os.path.join(d, "a.json")
            open(r, "w", encoding="utf-8").write("name,practitioners\nAlpha Dental,Jane Smith\n")
            open(ans, "w").write("[]")
            with mock.patch("aivis.audit.result_from_saved", side_effect=_Stop) as m:
                with self.assertRaises(_Stop):
                    cli.cmd_sample(self.args(roster=r, answers=ans, target="T", out=os.path.join(d, "o.html"),
                                             note="", label="L", date="2026-12-04"))
            got = m.call_args[0][4]
            self.assertIsInstance(got[0], RosterEntry)
            self.assertEqual(got[0].practitioners, ("Jane Smith",))

    def _order(self, d, **kw):
        intake = os.path.join(d, "i.json")
        json.dump(dict(order_id="ORD-1", business_name="Zed Dental", city=CITY, niche="dentist", plan="check",
                       paid_ref="x", paid=True), open(intake, "w"))
        import argparse
        a = argparse.Namespace(intake=intake, mode="paid", dry_run=False, allow_unpaid=False, cap=None,
                               out=d, roster="", pilot=False, fresh=False, approve_fresh_paid=False, **kw)
        with mock.patch("aivis.order.run_order", side_effect=OrderError("stop")) as m:
            with self.assertRaises(SystemExit):
                cli.cmd_order(a)
        return m.call_args.kwargs["roster"]

    def test_cmd_order_nppes_passes_entries_with_individuals(self):
        seen = []
        with tempfile.TemporaryDirectory() as d, mock.patch("urllib.request.urlopen", _urlopen(seen)):
            roster = self._order(d)
        _assert_full(self, roster)
        self.assertTrue(any("NPI-1" in u for u in seen))

    def test_cmd_order_csv_passes_entries(self):
        with tempfile.TemporaryDirectory() as d:
            r = os.path.join(d, "r.csv")
            open(r, "w", encoding="utf-8").write("name,practitioners\nAlpha Dental,Jane Smith\n")
            import argparse
            intake = os.path.join(d, "i.json")
            json.dump(dict(order_id="ORD-1", business_name="Zed Dental", city=CITY, niche="dentist", plan="check",
                           paid_ref="x", paid=True), open(intake, "w"))
            a = argparse.Namespace(intake=intake, mode="paid", dry_run=False, allow_unpaid=False, cap=None,
                                   out=d, roster=r, pilot=False, fresh=False, approve_fresh_paid=False)
            with mock.patch("aivis.order.run_order", side_effect=OrderError("stop")) as m:
                with self.assertRaises(SystemExit):
                    cli.cmd_order(a)
        self.assertIsInstance(m.call_args.kwargs["roster"][0], RosterEntry)


class Jobs(unittest.TestCase):
    def test_default_roster_fn_loads_individuals_and_passes_entries(self):
        seen = []
        order = dict(order_id="ORD-2", business_name="Zed Dental", city=CITY, niche="dentist", plan="check",
                     paid_ref="x", paid=True)
        with mock.patch("urllib.request.urlopen", _urlopen(seen)), \
                mock.patch.object(jobs, "run_order", side_effect=_Stop) as m:
            with self.assertRaises(jobs.JobFailed):     # run_order stops here: only the roster it got matters
                jobs.build_report(order, 5.0)
        self.assertTrue(any("NPI-1" in u for u in seen))
        _assert_full(self, m.call_args.kwargs["roster"])


class MarketCache(unittest.TestCase):
    def test_build_market_cache_passes_csv_entries(self):
        src = open(os.path.join(os.path.dirname(__file__), "..", "..", "site", "build_market_cache.py")).read()
        self.assertIn("roster = from_csv(a.roster)", src)
        self.assertNotIn("e.name for e in from_csv", src)


if __name__ == "__main__":
    unittest.main()
