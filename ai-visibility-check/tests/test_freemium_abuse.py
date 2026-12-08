"""CR-AVC-FREEMIUM part A, acceptance 4 and 8: unlock limit, daily repeat, existing limits, no extra provider call."""
import freemium
import freemium_base as fb
from freemium_base import GOOD
import server


class Abuse(fb.FreemiumCase):
    def test_eleventh_unlock_in_an_hour_is_refused_and_the_window_moves(self):
        job, _, _ = self.run_check()
        for i in range(10):
            self.assertEqual(self.unlock(job)[0], 200, i)
        st, out, _ = self.unlock(job)
        self.assertEqual(st, 429)
        self.assertNotIn("names", out)
        self.assertEqual(self.unlock(job, headers={"X-Forwarded-For": "203.0.113.50"})[0], 200)   # another address
        freemium.UNLOCK_LOG["127.0.0.1"][:] = [self.now - 3601] * 10          # an hour later, the window has moved
        self.assertEqual(self.unlock(job)[0], 200)

    def test_invalid_attempts_count_too(self):
        job, _, _ = self.run_check()
        for _ in range(10):
            self.assertEqual(self.unlock(job, {**GOOD, "email": "bad"})[0], 400)
        self.assertEqual(self.unlock(job)[0], 429)

    def test_same_business_again_today_gets_the_same_job_without_a_provider_call(self):
        job, post, _ = self.run_check()
        calls = fb.Provider.calls
        job2, post2, poll2 = self.run_check()
        self.assertEqual(job2, job)
        self.assertEqual(fb.Provider.calls, calls)
        self.assertEqual(poll2["status"], "done")
        self.assertEqual(len(poll2["names"]["names"]), 3)
        self.assertNotIn(fb.SOURCE, str(poll2))
        self.assertEqual(len(server.CHECK_LOG.get("127.0.0.1", [])), 1)       # no second slot used

    def test_variants_of_the_same_name_are_the_same_check(self):
        job, _, _ = self.run_check()
        self.assertEqual(self.run_check({"business": "  ZED   plumbing "})[0], job)

    def test_repeat_with_the_job_gone_is_the_busy_message(self):
        self.run_check()
        self.now += server.JOB_KEEP_SECONDS + 5
        server.JOBS.clear(); server.JOB_META.clear(); freemium.HELD.clear()
        st, out, _ = self.jcall("POST", "/api/check", fb.FORM)
        self.assertEqual((st, out["error"]), (429, server.BUSY_MSG))

    def test_other_address_other_business_and_next_day_are_new_checks(self):
        job, _, _ = self.run_check()
        self.assertNotEqual(self.run_check({"business": "Other Plumbing"})[0], job)
        self.assertNotEqual(self.run_check(headers={"X-Forwarded-For": "203.0.113.7"})[0], job)
        self.now += 86400
        self.assertNotEqual(self.run_check()[0], job)

    def test_flag_off_has_no_daily_rule(self):
        fb.os.environ.pop("AVC_FREEMIUM_UI")
        a, _, _ = self.run_check()
        self.assertNotEqual(self.run_check()[0], a)

    def test_existing_per_hour_limit_still_applies(self):
        for i in range(server.FREE_PER_HOUR):
            self.assertEqual(self.jcall("POST", "/api/check", {**fb.FORM, "business": f"Biz Number{i} Plumbing"})[0], 200)
        self.assertEqual(self.jcall("POST", "/api/check", {**fb.FORM, "business": "One More Plumbing"})[0], 429)
        self.assertEqual(server.FREE_PER_HOUR, 5)
