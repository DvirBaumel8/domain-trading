"""CR-AVC-FINDING acceptance 5: lane limits, shared cap and floor, the public check is not disturbed. Offline."""
import os
import findings_base as fb
from findings_base import lead
import findings
from aivis import free_caps, free_config as fc

USD = fc.check_usd("openai")


class Lane(fb.FindingsCase):
    def fill(self, n, start=0):
        self.intake([lead(i) for i in range(start, start + n)])

    def test_26th_lead_in_a_day_stays_queued_and_runs_next_day(self):
        self.fill(26)
        self.assertEqual([self.work() for _ in range(25)], ["processed"] * 25)
        self.assertEqual(self.work(), "capped")
        self.assertEqual(self.work(), "capped")
        self.assertEqual(len(self.opener.reqs), 25)
        queued = [r for r in findings._load_all(self.store).values() if r["status"] == "queued"]
        self.assertEqual([r["reason"] for r in queued], ["cap_reached"])
        self.now += 86400
        self.assertEqual(self.work(), "processed")
        self.assertEqual(self.work(), "idle")
        self.assertEqual(len(self.opener.reqs), 26)

    def test_daily_max_env(self):
        os.environ["AVC_FINDINGS_DAILY_MAX"] = "2"
        self.fill(3)
        self.assertEqual([self.work() for _ in range(3)], ["processed", "processed", "capped"])

    def test_monthly_budget_stops_the_lane_and_a_new_month_resumes(self):
        os.environ["AVC_FINDINGS_MONTHLY_USD"] = "0.05"
        self.fill(4)
        self.assertEqual([self.work() for _ in range(3)], ["processed", "processed", "capped"])
        self.now += 31 * 86400          # next month (and day)
        self.assertEqual(self.work(), "processed")

    def test_default_budget_is_four_dollars(self):
        self.assertEqual(fc.findings_monthly_usd(), 4.00)
        self.assertEqual(fc.findings_daily_max(), 25)
        os.environ["AVC_FINDINGS_MONTHLY_USD"] = "nonsense"
        self.assertEqual(fc.findings_monthly_usd(), 4.00)

    def test_shared_floor_keeps_one_dollar_for_the_public_check(self):
        self.fill(2)
        self.assertTrue(self.led.try_reserve("openai", 3.97))        # the public check already used some
        self.assertEqual(self.work(), "capped")                      # 3.97 + 0.0356 would leave less than $1.00
        self.assertEqual(self.opener.reqs, [])
        self.assertTrue(self.led.try_reserve("openai", USD))         # a public check at that moment still works
        self.assertLessEqual(self.led.spent("openai"), 5.0)

    def test_lane_never_passes_four_of_the_five_dollar_cap(self):
        os.environ["AVC_FINDINGS_MONTHLY_USD"] = "50"                # a budget above the cap is still held by the floor
        os.environ["AVC_FINDINGS_DAILY_MAX"] = "1000"
        self.fill(1)
        self.led.try_reserve("openai", 3.98)
        self.fill(1, 1)
        self.assertEqual(self.work(), "capped")
        self.assertLessEqual(self.led.spent("openai"), 4.0)

    def test_lane_spend_counts_in_the_shared_total(self):
        self.fill(2)
        before = self.led.spent("openai")
        self.work(); self.work()
        self.assertGreater(self.led.spent("openai"), before)
        self.assertLess(self.led.spent("openai"), 0.1)       # settled to the real cost, not left at the reservation

    def test_25_lane_calls_then_the_public_check_still_reserves_on_openai(self):
        self.led = free_caps.install(free_caps.CapLedger(clock=lambda: self.now, lane_load=None, lane_save=None))   # real daily limits
        self.fill(25)
        self.assertEqual([self.work() for _ in range(25)], ["processed"] * 25)
        self.assertGreater(self.led.spent("openai"), 0)
        day = self.led._day_rec()
        self.assertEqual((day["checks"], day["spent_usd"]["openai"]), (0, 0.0))     # the daily slice and slots are untouched
        self.assertFalse(self.led.daily_checks_full())
        self.assertTrue(self.led.daily_room("openai", USD))
        self.assertEqual(self.led.reserve_reason("openai", USD), None)             # the public check's reserve works
        self.assertTrue(self.led.claim_check())

    def test_public_path_unchanged_daily_slice_still_applies(self):
        led = free_caps.CapLedger(clock=lambda: self.now)
        slice_ = led.daily_cap("openai")
        self.assertTrue(led.try_reserve("openai", slice_ - 0.001))
        self.assertEqual(led.reserve_reason("openai", USD), "daily_cap_reached")

    def test_lane_counters_are_stored_as_counts_only(self):
        self.fill(1)
        self.work()
        names = sorted(os.listdir(os.path.join(self.tmp, "orders", "findings", "lane")))
        self.assertEqual(names, ["day-2026-12-08.json", "month-2026-12.json"])
        import json
        rec = json.load(open(os.path.join(self.tmp, "orders", "findings", "lane", names[1])))
        self.assertEqual(set(rec), {"month", "calls", "leads", "spent_usd"})

    def test_health_lane_open_follows_the_limits(self):
        os.environ["AVC_FINDINGS_DAILY_MAX"] = "1"
        self.assertIs(self.jcall("GET", "/health/full")[1]["findings_lane_open"], True)
        self.fill(1); self.work()
        self.assertIs(self.jcall("GET", "/health/full")[1]["findings_lane_open"], False)
        os.environ.pop("OPENAI_API_KEY")
        self.now += 86400
        self.assertIs(self.jcall("GET", "/health/full")[1]["findings_lane_open"], False)

    def test_worker_needs_a_key(self):
        os.environ.pop("OPENAI_API_KEY")
        self.fill(1)
        self.assertEqual(self.work(), "off")
        self.assertFalse(findings.start_worker(lambda: self.store, self.roster))
