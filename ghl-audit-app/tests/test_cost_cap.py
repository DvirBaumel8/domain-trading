"""Part 1: the real cost cap. Offline (NoNetwork) and fail closed."""
import os, urllib.request

import config, scan, service, store as st
from tests.base import Base, CostScanner, NoNetwork


class FakeCostScanner(CostScanner):
    """Stored answers, a fixed cost; with fail_after the cost accrues and then ScanError is raised."""
    def __init__(self, cost, fail_after=False, **kw):
        super().__init__(cost, **kw)
        self.fail_after = fail_after

    def answer(self, question, category):
        names = super().answer(question, category)
        if self.fail_after:
            raise scan.ScanError("engine_down")
        return names


class NoCost:
    def answer(self, question, category):
        return ["Example Pro Services"]


class BadCost(NoCost):
    def __init__(self, v):
        self.cost_usd = v


def month():
    return st.month_of(st.now())


class TestCostCap(NoNetwork, Base):
    def run_one(self, i, scanner, **extra):
        return service.run_scan(self.store, self.crm, "inst1", "form", {"business": "Bright Smile Dental", "email": f"u{i}@x.co", "category": "dentist"},
                                ip=f"10.0.{i // 250}.{i % 250}", scanner=scanner)

    def nothing_booked(self):
        for n in ("charge", "event", "note", "tag", "webhook"):
            self.assertEqual(self.crm.names(n), [], n)

    def test_p1_network_guard_is_active(self):
        with self.assertRaises(AssertionError):
            urllib.request.urlopen("http://127.0.0.1:1/")

    def test_p1_defaults_pinned(self):
        c = config.get()
        self.assertEqual(c["COST_PER_SCAN_USD"], 0.25)
        self.assertEqual(c["GLOBAL_SPEND_CAP_USD"], 20.0)
        self.assertIs(c["LIVE_AI"], False)
        self.assertIs(c["AI_PAUSE"], False)
        os.environ.pop("AUDIT_LIVE_BILLING")          # Base turns billing on for its own tests
        self.assertIs(config.get()["LIVE_BILLING"], False)

    def test_p1_live_floor(self):
        os.environ.update({"AUDIT_LIVE_AI": "1", "AUDIT_COST_PER_SCAN_USD": "0.04"})
        self.assertEqual(config.get()["COST_PER_SCAN_USD"], 0.25)
        os.environ["AUDIT_COST_PER_SCAN_USD"] = "0.5"
        self.assertEqual(config.get()["COST_PER_SCAN_USD"], 0.5)
        del os.environ["AUDIT_LIVE_AI"]
        os.environ["AUDIT_COST_PER_SCAN_USD"] = "0.04"
        self.assertEqual(config.get()["COST_PER_SCAN_USD"], 0.04)

    def test_p1_cap_stops_at_80_scans(self):
        os.environ.update({"AUDIT_DEFAULT_DAY_CAP": "200", "AUDIT_DEFAULT_MONTH_CAP": "2000", "AUDIT_MAX_DAY_CAP": "200",
                           "AUDIT_MAX_MONTH_CAP": "2000", "AUDIT_IP_DAILY": "100000", "AUDIT_VISITOR_DAILY": "100000"})
        self.store.put_installer(id="inst1", brand="B", questions=["Who is the best dentist in Raleigh?"])
        outs = [self.run_one(i, FakeCostScanner(0.25)) for i in range(81)]
        self.assertTrue(all(o["ok"] for o in outs[:80]))
        self.assertFalse(outs[80]["ok"])
        self.assertEqual((outs[80]["code"], outs[80]["status"]), ("global_cap", 429))
        self.assertEqual(self.store.spend_micro(month()), 20_000_000)
        for n in ("charge", "event", "note", "tag"):
            self.assertEqual(len(self.crm.names(n)), 80, n)
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM scans WHERE status='started'").fetchone()[0], 0)

    def test_p1_cap_counts_real_cost_when_known(self):
        os.environ.update({"AUDIT_GLOBAL_SPEND_CAP_USD": "1.00", "AUDIT_COST_PER_SCAN_USD": "0.25"})
        outs = [self.run_one(i, FakeCostScanner(0.10)) for i in range(9)]
        self.assertTrue(all(o["ok"] for o in outs[:8]))
        self.assertEqual(outs[8]["code"], "global_cap")
        self.assertEqual(self.store.spend_micro(month()), 800_000)

    def test_p1_real_cost_above_reservation_is_booked(self):
        os.environ.update({"AUDIT_GLOBAL_SPEND_CAP_USD": "1.00", "AUDIT_COST_PER_SCAN_USD": "0.25"})
        outs = [self.run_one(i, FakeCostScanner(0.40)) for i in range(3)]
        self.assertTrue(outs[0]["ok"] and outs[1]["ok"])
        self.assertEqual(outs[2]["code"], "global_cap")
        self.assertEqual(self.store.spend_micro(month()), 800_000)

    def test_p1_failed_scan_books_real_spend(self):
        out = self.run_one(1, FakeCostScanner(0.10, fail_after=True))
        self.assertFalse(out["ok"])
        self.assertEqual(out["status"], 502)
        row = self.store.db.execute("SELECT status, cost_micro FROM scans").fetchone()
        self.assertEqual((row["status"], row["cost_micro"]), ("failed", 100_000))
        self.nothing_booked()
        self.assertEqual(service.usage(self.store, "inst1")["day"]["used"], 0)
        self.assertEqual(self.store.spend_micro(month()), 100_000)

    def test_p1_unknown_cost_books_reservation(self):
        for i, sc in enumerate((NoCost(), BadCost(float("nan")), BadCost(-1), BadCost("x"), BadCost(True))):
            self.assertTrue(self.run_one(i, sc)["ok"])
        costs = [r[0] for r in self.store.db.execute("SELECT cost_micro FROM scans")]
        self.assertEqual(costs, [250_000] * 5)

    def test_p1_cap_fails_closed(self):
        os.environ["AUDIT_GLOBAL_SPEND_CAP_USD"] = "0"
        self.assertEqual(config.get()["GLOBAL_SPEND_CAP_USD"], 0.0)
        self.assertEqual(self.run_one(1, FakeCostScanner(0.01))["code"], "global_cap")
        for bad in ("abc", "-5", "nan"):
            os.environ["AUDIT_GLOBAL_SPEND_CAP_USD"] = bad
            self.assertEqual(config.get()["GLOBAL_SPEND_CAP_USD"], 20.0, bad)

    def test_p1_stub_scans_cost_nothing(self):
        for i in range(6):
            self.assertTrue(self.run_one(i, scan.make_scanner())["ok"], i)
        self.assertEqual(self.store.spend_micro(month()), 0)
        os.environ["AUDIT_GLOBAL_SPEND_CAP_USD"] = "0.1"          # the reservation (0.25) is still checked at begin
        self.assertEqual(self.run_one(9, scan.make_scanner())["code"], "global_cap")

    def test_p1_second_installer_shares_cap(self):
        os.environ.update({"AUDIT_GLOBAL_SPEND_CAP_USD": "0.30"})
        self.store.put_installer(id="inst2", brand="Other", questions=[])
        ok = service.run_scan(self.store, self.crm, "inst2", "form", {"business": "Bright Smile Dental", "email": "o@x.co"}, scanner=FakeCostScanner(0.25))
        self.assertTrue(ok["ok"])
        self.assertEqual(self.post_form()[0], 429)
