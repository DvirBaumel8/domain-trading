"""Issue B: plans, weekly schedule, scaling spend caps, Gemini caller, plan webhooks. Fake callers only, no network."""
import io, json, os, sys, unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_runs import RunsBase  # noqa: E402
from test_oauth import OAuthCase  # noqa: E402
import config, oauth, page, runs, store, tiers  # noqa: E402

ALL_KEYS = dict(OPENAI_API_KEY="k", GEMINI_API_KEY="k", ANTHROPIC_API_KEY="k", PERPLEXITY_API_KEY="k")


def D(y, m, d, h=12):
    return datetime(y, m, d, h, tzinfo=timezone.utc)


class TestEffectivePlan(RunsBase):
    NOW = D(2026, 12, 20)

    def eff(self, plan, installed="2026-12-10T00:00:00+00:00"):
        return tiers.effective_plan({"plan": plan, "installed_at": installed}, self.NOW)

    def test_table(self):
        self.assertEqual(self.eff("pro"), "pro")
        self.assertEqual(self.eff("paid"), "pro")
        self.assertEqual(self.eff("free"), "free")
        self.assertEqual(self.eff("trial", "2026-12-10T00:00:00+00:00"), "trial")        # 10 days
        self.assertEqual(self.eff("trial", "2026-12-06T12:00:01+00:00"), "trial")        # just under 14 days
        self.assertEqual(self.eff("trial", "2026-12-06T12:00:00+00:00"), "free")         # exactly 14 days
        self.assertEqual(self.eff("trial", "2026-12-05T00:00:00+00:00"), "free")         # 15 days
        for junk in ("", None, "enterprise", "PRO!!", 5):
            self.assertEqual(self.eff(junk), "free", repr(junk))
        self.assertEqual(self.eff("trial", "not a date"), "free")
        self.assertEqual(tiers.effective_plan({}, self.NOW), "free")

    def test_page_alias(self):
        self.assertEqual(page.TRIAL_DAYS, tiers.TRIAL_DAYS)
        self.assertEqual(tiers.TRIAL_DAYS, 14)

    def test_entitlements(self):
        f, p, t = (tiers.entitlements(x) for x in ("free", "pro", "trial"))
        self.assertEqual((f["engines"], f["max_prompts"], f["every_weeks"], f["max_locations_per_agency"]),
                         (("openai", "gemini"), 3, 2, 1))
        for e in (p, t):
            self.assertEqual((e["engines"], e["max_prompts"], e["every_weeks"], e["max_locations_per_agency"]),
                             (("openai", "gemini", "anthropic", "perplexity"), 10, 1, None))
        self.assertEqual(tiers.entitlements("garbage")["engines"], ("openai", "gemini"))
        os.environ.update(GHL_FREE_MAX_PROMPTS="5", GHL_FREE_EVERY_WEEKS="4", GHL_FREE_MAX_LOCATIONS="2")
        f = tiers.entitlements("free")
        self.assertEqual((f["max_prompts"], f["every_weeks"], f["max_locations_per_agency"]), (5, 4, 2))
        os.environ.update(GHL_FREE_MAX_PROMPTS="99", GHL_FREE_EVERY_WEEKS="0", GHL_FREE_MAX_LOCATIONS="x")
        f = tiers.entitlements("free")
        self.assertEqual((f["max_prompts"], f["every_weeks"], f["max_locations_per_agency"]), (3, 2, 1))
        for k in ("GHL_FREE_MAX_PROMPTS", "GHL_FREE_EVERY_WEEKS", "GHL_FREE_MAX_LOCATIONS"):
            os.environ.pop(k)

    def test_runs_engines_is_four_in_order(self):
        self.assertEqual(runs.ENGINES, ("openai", "gemini", "anthropic", "perplexity"))
        self.assertEqual(set(runs.CALLERS), set(runs.ENGINES))


class TestFreeNeverCallsProEngines(RunsBase):
    """test_free_never_calls_claude_or_perplexity: the acceptance test for entitlements."""

    def setUp(self):
        super().setUp()
        os.environ.update(ALL_KEYS)

    def check(self, n_expected=3):
        engines = [c[0] for c in self.calls]
        self.assertEqual(engines.count("anthropic"), 0)
        self.assertEqual(engines.count("perplexity"), 0)
        self.assertEqual(engines.count("openai"), n_expected)
        self.assertEqual(engines.count("gemini"), n_expected)

    def test_free_never_calls_claude_or_perplexity(self):
        self.loc("F1", plan="free")                            # 10 default prompts, Free runs the first 3
        runs.tick(D(2026, 12, 2))
        self.check()
        self.calls.clear()
        self.assertTrue(runs.run_now("F1", D(2026, 12, 3))["started"])
        self.check()
        self.calls.clear()
        run = runs.execute_run(self.store.get_location("F1"), "direct", D(2026, 12, 4))
        self.check()
        self.assertEqual(set(run["engines"]), {"openai", "gemini"})

    def test_garbage_plan_is_free(self):
        self.loc("G1", plan="enterprise-gold")
        runs.tick(D(2026, 12, 2))
        self.check()
        self.calls.clear()
        runs.run_now("G1", D(2026, 12, 3))
        self.check()

    def test_trial_after_14_days_is_free(self):
        self.loc("T1", plan="trial", installed="2026-11-19T00:00:00+00:00")        # 15 days old on Dec 4
        runs.tick(D(2026, 12, 4))
        self.check()

    def test_trial_inside_14_days_gets_everything(self):
        self.loc("T1", plan="trial", installed="2026-11-25T00:00:00+00:00")
        runs.tick(D(2026, 12, 4))
        self.assertEqual({c[0] for c in self.calls}, set(runs.ENGINES))
        self.assertEqual(len(self.calls), 40)

    def test_pro_gets_all_four_and_all_prompts(self):
        self.loc("P1", plan="pro")
        runs.tick(D(2026, 12, 2))
        self.assertEqual(len(self.calls), 40)

    def test_saved_prompts_kept_free_runs_first_n(self):
        self.loc("F1", plan="free")
        self.store.replace_prompts("F1", [f"p{i}" for i in range(8)])
        runs.tick(D(2026, 12, 2))
        self.assertEqual(sorted({c[2] for c in self.calls}), ["p0", "p1", "p2"])
        self.assertEqual(len(self.store.list_prompts("F1")), 8)

    def test_missing_gemini_key_free_runs_chatgpt_only(self):
        os.environ.pop("GEMINI_API_KEY")
        self.loc("F1", plan="free")
        res = runs.execute_run(self.store.get_location("F1"), "k", D(2026, 12, 2))
        self.assertEqual(res["engines"]["gemini"]["status"], "not_configured")
        self.assertEqual({c[0] for c in self.calls}, {"openai"})

    def test_free_limit_per_agency(self):
        self.loc("F1", plan="free", installed="2026-11-01T00:00:00+00:00")
        self.loc("F2", plan="free", installed="2026-11-02T00:00:00+00:00")
        self.loc("F3", plan="free", installed="2026-11-02T00:00:00+00:00", agency="B")
        res = runs.tick(D(2026, 12, 1))                         # Dec 1 2026 is in an even Free week anyway: install runs
        self.assertEqual(sorted(s["location_id"] for s in res["started"]), ["F1", "F3"])
        self.assertEqual(res["skipped_free"], ["F2"])
        self.assertEqual(runs.run_now("F2", D(2026, 12, 2)), {"started": False, "reason": "free_limit"})
        self.assertTrue(runs.run_now("F1", D(2026, 12, 2))["started"])
        os.environ["GHL_FREE_MAX_LOCATIONS"] = "2"
        self.assertTrue(runs.run_now("F2", D(2026, 12, 2))["started"])
        self.assertIn("free_limit", page.RUN_MESSAGES)


class TestWeeklySchedule(RunsBase):
    def setUp(self):
        super().setUp()
        os.environ["OPENAI_API_KEY"] = "k"

    def keys(self, loc, start, days, hours=(12,)):
        """Tick on every day (and hour) in a range with the frozen clock; return the keys that started."""
        out = []
        for d in range(days):
            for h in hours:
                for _ in range(5):                              # five ticks: repeats are no-ops
                    t = (start + timedelta(days=d)).replace(hour=h)
                    out += [s["key"] for s in runs.tick(t)["started"] if s["location_id"] == loc]
        return out

    def test_week_key(self):
        self.assertEqual(runs.week_key(D(2026, 12, 7, 0))[0], "2026-W50")
        self.assertEqual(runs.week_key(D(2026, 12, 13, 23))[0], "2026-W50")
        self.assertEqual(runs.week_key(D(2026, 12, 7, 0))[1], D(2026, 12, 7, 0))
        self.assertEqual(runs.week_key(D(2026, 12, 13, 23))[1], D(2026, 12, 7, 0))
        self.assertEqual(runs.week_key(D(2026, 12, 31))[0], "2026-W53")        # ISO week 53
        self.assertEqual(runs.week_key(D(2027, 1, 3))[0], "2026-W53")
        self.assertEqual(runs.week_key(D(2027, 1, 4))[0], "2027-W01")
        self.assertEqual(runs.week_key(D(2027, 1, 4))[1], D(2027, 1, 4, 0))

    def test_pro_once_per_week_across_month_and_year_boundary(self):
        self.loc("P1", plan="pro", installed="2026-11-01T00:00:00+00:00")
        keys = self.keys("P1", D(2026, 11, 30, 0), 36)           # 30 Nov 2026 .. 4 Jan 2027
        self.assertEqual(keys[0], "install")
        self.assertEqual(keys[1:], ["2026-W49", "2026-W50", "2026-W51", "2026-W52", "2026-W53", "2027-W01"])
        self.assertEqual(len(self.runs_of("P1")), 7)

    def test_week_53_to_next_year_two_calendar_days(self):
        self.loc("P1", plan="pro", installed="2026-11-01T00:00:00+00:00")
        runs.tick(D(2026, 12, 28, 0))                               # install run (Mon, W53 start is Dec 28)
        self.assertEqual([s["key"] for s in runs.tick(D(2026, 12, 28, 1))["started"]], ["2026-W53"])
        self.assertEqual(runs.tick(D(2027, 1, 3, 23))["started"], [])
        self.assertEqual([s["key"] for s in runs.tick(D(2027, 1, 4, 0))["started"]], ["2027-W01"])

    def test_free_runs_only_its_weeks(self):
        """Free: the latest run + 2 weeks (CR-ghl-page-polish-r2 item 4; was calendar parity)."""
        self.loc("F1", plan="free", installed="2026-11-01T00:00:00+00:00")
        keys = self.keys("F1", D(2026, 12, 1, 0), 42)               # 1 Dec .. 11 Jan
        self.assertEqual(keys, ["install", "2026-W51", "2026-W53"])   # 1 Dec, then 15 Dec, then 29 Dec

    def test_free_every_weeks_env(self):
        self.loc("F1", plan="free", installed="2026-10-01T00:00:00+00:00")
        runs.tick(D(2026, 12, 1))                                   # install
        os.environ["GHL_FREE_EVERY_WEEKS"] = "1"
        keys = self.keys("F1", D(2026, 12, 7, 0), 14)
        self.assertEqual(keys, ["2026-W50", "2026-W51"])
        os.environ["GHL_FREE_EVERY_WEEKS"] = "4"
        eligible = [w for w in range(0, 8) if ((D(2026, 12, 7) + timedelta(days=7 * w)).toordinal() // 7) % 4 == 0]
        self.assertEqual(len(eligible), 2)

    def test_install_run_once_and_mid_week_install_waits(self):
        self.loc("P1", plan="pro", installed="2026-12-09T10:00:00+00:00")        # Wednesday of W50
        self.assertEqual([s["key"] for s in runs.tick(D(2026, 12, 9, 11))["started"]], ["install"])
        for _ in range(5):
            self.assertEqual(runs.tick(D(2026, 12, 9, 12))["started"], [])
        self.assertEqual(runs.tick(D(2026, 12, 13, 23))["started"], [])          # rest of W50: nothing
        self.assertEqual([s["key"] for s in runs.tick(D(2026, 12, 14, 0))["started"]], ["2026-W51"])

    def test_old_claims_do_not_collide(self):
        self.loc("P1", plan="pro", installed="2026-11-01T00:00:00+00:00")
        self.store.claim_run("P1", "install")
        self.store.claim_run("P1", "2026-12-01")
        self.store.claim_run("P1", "2026-12-15")
        self.assertEqual([s["key"] for s in runs.tick(D(2026, 12, 16))["started"]], ["2026-W51"])   # the one accepted extra run

    def test_next_run_date(self):
        self.assertEqual(runs.next_run_date(D(2026, 12, 9), 1), "2026-12-14")
        self.assertEqual(runs.next_run_date(D(2026, 12, 14), 1), "2026-12-21")
        n = runs.next_run_date(D(2026, 12, 9), 2)
        d = datetime.strptime(n, "%Y-%m-%d")
        self.assertEqual(d.weekday(), 0)
        self.assertIn(n, ("2026-12-14", "2026-12-21"))
        self.assertEqual((d.toordinal() // 7) % 2, 0)

    def test_page_shows_next_run_for_plan(self):
        self.loc("F1", plan="free")
        t = page._utc_now()
        v = page.page_view("F1")
        self.assertEqual(v["next_run"], runs.next_run_date(t, 2))
        self.assertEqual(v["plan"], "free")
        self.assertTrue(v["upgrade"])
        self.assertEqual(v["entitlements"]["engines"], ("openai", "gemini"))


class TestScalingCaps(RunsBase):
    NOW = D(2026, 12, 10)

    def setUp(self):
        super().setUp()
        os.environ["OPENAI_API_KEY"] = "k"

    def paid(self, n, start=0):
        for i in range(start, start + n):
            self.loc(f"P{i}", plan="pro", agency=f"A{i}")

    def app_cap(self):
        return runs.caps(self.store.get_location("P0") or {"id": "x", "plan": "pro"}, self.NOW)["app_cap"]

    def test_scale_with_paid_locations(self):
        probe = {"id": "probe", "plan": "free", "installed_at": "2020-01-01T00:00:00+00:00"}
        cap = lambda: runs.caps(probe, self.NOW)["app_cap"]
        self.assertEqual(cap(), 3.0)                                # 0 paid: the free pool
        self.paid(1)
        self.assertAlmostEqual(cap(), 5.5)
        self.paid(4, 1)
        self.assertAlmostEqual(cap(), 15.5)                         # 5 paid
        self.paid(2, 5)
        self.assertEqual(cap(), 20.0)                               # 7 paid: 20.5 clipped by the ceiling
        self.paid(13, 7)
        self.assertEqual(cap(), 20.0)                               # 20 paid: still clipped
        os.environ["GHL_MONTHLY_CAP_USD"] = "60"
        self.assertAlmostEqual(cap(), 53.0)                         # 3 + 2.5 x 20
        os.environ["GHL_MONTHLY_CAP_USD"] = "10"
        self.assertEqual(cap(), 10.0)                               # ceiling below the formula wins

    def test_trial_counts_as_paid_free_and_inactive_do_not(self):
        self.loc("T1", plan="trial", installed="2026-12-05T00:00:00+00:00")
        self.loc("T2", plan="trial", installed="2026-10-05T00:00:00+00:00")        # expired: free
        self.loc("F1", plan="free")
        self.loc("X1", plan="pro")
        self.store._tx(lambda: self.store._exec("UPDATE installs SET status='uninstalled' WHERE location_id='X1'"))
        self.assertAlmostEqual(runs.caps(self.store.get_location("F1"), self.NOW)["app_cap"], 5.5)

    def test_free_location_cap_and_before_call(self):
        self.loc("F1", plan="free")
        loc = self.store.get_location("F1")
        os.environ["GHL_FREE_LOCATION_CAP_USD"] = "0.03"
        res = runs.execute_run(loc, "k", self.NOW)
        self.assertEqual(len(self.calls), 2)                        # 3rd call (0.036) would cross 0.03
        self.assertEqual(res["status"], "cap_reached")
        self.assertLessEqual(self.store.spend_total("2026-12", "F1"), 0.03 + 1e-9)

    def test_free_pool_stops_free_only(self):
        os.environ["GHL_FREE_POOL_USD"] = "0.05"
        self.loc("F1", plan="free", agency="A")
        self.loc("F2", plan="free", agency="B")
        self.loc("P1", plan="pro", agency="C")
        for l in ("F1", "F2"):
            runs.execute_run(self.store.get_location(l), "k", self.NOW)
        free_calls = len(self.calls)
        self.assertEqual(free_calls, 4)                             # 4 x 0.012 = 0.048 <= 0.05, the 5th would cross
        self.assertLessEqual(self.store.spend_total("2026-12", "F1") + self.store.spend_total("2026-12", "F2"), 0.05 + 1e-9)
        runs.execute_run(self.store.get_location("P1"), "k", self.NOW)
        self.assertEqual(len(self.calls) - free_calls, 10)          # Pro is unaffected by the exhausted pool

    def test_extra_spend_from_uninstalled_counts_app_wide(self):
        self.paid(1)
        self.store.add_spend("2026-12-02", "openai", 5.45, None)    # null location id
        res = runs.execute_run(self.store.get_location("P0"), "k", self.NOW)
        self.assertEqual(len(self.calls), 4)                        # 5.45 + 4 x 0.012 = 5.498 <= 5.5
        self.assertEqual(res["status"], "cap_reached")

    def test_ceiling_wins_over_everything(self):
        os.environ["GHL_PER_LOCATION_CAP_USD"] = "100"
        os.environ["GHL_FREE_POOL_USD"] = "100"
        os.environ["GHL_MONTHLY_CAP_USD"] = "0.05"
        self.paid(2)
        for i in range(2):
            runs.execute_run(self.store.get_location(f"P{i}"), "k", self.NOW)
        self.assertLessEqual(self.store.spend_total("2026-12"), 0.05 + 1e-9)
        self.assertEqual(len(self.calls), 4)

    def test_invalid_env_falls_back(self):
        for k, default in (("GHL_PER_LOCATION_CAP_USD", 2.5), ("GHL_FREE_LOCATION_CAP_USD", 0.3),
                           ("GHL_FREE_POOL_USD", 3.0), ("GHL_MONTHLY_CAP_USD", 20.0), ("GHL_PRICE_OPENAI_USD", 0.012),
                           ("GHL_PRICE_GEMINI_USD", 0.002), ("GHL_PRICE_ANTHROPIC_USD", 0.011),
                           ("GHL_PRICE_PERPLEXITY_USD", 0.006)):
            for bad in ("abc", "-1", "nan", "inf"):
                os.environ[k] = bad
                self.assertEqual(config.get()[k], default, (k, bad))
            os.environ.pop(k)
        os.environ["GHL_PRICE_OPENAI_USD"] = "0"
        self.assertEqual(runs.price_of("openai"), 0.012)            # a zero price would hide spend
        os.environ["GHL_PRICE_OPENAI_USD"] = "0.02"
        self.assertEqual(runs.price_of("openai"), 0.02)

    def test_prices_recorded_flat_per_call(self):
        self.loc("P1", plan="pro")
        os.environ.update(ALL_KEYS)
        runs.execute_run(self.store.get_location("P1"), "k", self.NOW)
        self.assertAlmostEqual(self.store.spend_total("2026-12", "P1"), 10 * (0.012 + 0.002 + 0.011 + 0.006))
        self.assertEqual(runs.PRICE_PER_CALL_USD, {"openai": 0.012, "gemini": 0.002, "anthropic": 0.011, "perplexity": 0.006})

    def test_page_run_uses_caps(self):
        from test_page import Req as PReq
        os.environ["GHL_SHARED_SECRET"] = "s3cret"
        self.loc("F1", plan="free")
        self.store.add_spend("2026-12-02", "openai", 0.3, "F1")
        ctx = page.encrypt_context({"userId": "u", "activeLocation": "F1"}, "s3cret")
        with mock.patch.object(page, "now", lambda: D(2026, 12, 10).timestamp()):
            st, r = page.handle_run(PReq(body={"context": ctx}))
        self.assertEqual(st, 429)
        self.assertIn("cap_reached", r.body.decode())
        self.assertEqual(self.calls, [])


class TestGemini(RunsBase):
    def test_request_has_no_tools_or_grounding(self):
        body = runs.gemini_request("best plumber in Austin")
        self.assertNotIn("tools", body)
        self.assertNotIn("google_search", json.dumps(body).lower())
        self.assertNotIn("googlesearch", json.dumps(body).lower())
        self.assertEqual(body["generationConfig"]["maxOutputTokens"], 700)

    def test_caller_posts_plain_request_key_in_header(self):
        os.environ["GEMINI_API_KEY"] = "gem-secret-key"
        seen = {}

        def fake_urlopen(req, timeout=None):
            seen.update(url=req.full_url, payload=json.loads(req.data), headers={k.lower(): v for k, v in req.header_items()})
            return io.BytesIO(json.dumps({"candidates": [{"content": {"parts": [{"text": "1. **A**"}, {"text": " b", "thought": True}]}}]}).encode())
        with mock.patch.object(runs, "_urlopen", fake_urlopen):
            out = runs._call_gemini("q", {})
        self.assertEqual(out, {"text": "1. **A**", "sources": []})
        self.assertNotIn("tools", seen["payload"])
        self.assertNotIn("google_search", json.dumps(seen["payload"]).lower())
        self.assertEqual(seen["headers"]["x-goog-api-key"], "gem-secret-key")
        self.assertNotIn("gem-secret-key", seen["url"])
        self.assertNotIn("key=", seen["url"])
        self.assertIn("gemini-3.5-flash-lite:generateContent", seen["url"])
        os.environ["GHL_GEMINI_MODEL"] = "gemini-x/../y"
        with mock.patch.object(runs, "_urlopen", fake_urlopen):
            runs._call_gemini("q", {})
        self.assertNotIn("/../", seen["url"])
        os.environ.pop("GHL_GEMINI_MODEL")

    def test_failed_call_records_no_spend_and_echoes_nothing(self):
        os.environ.update(OPENAI_API_KEY="", GEMINI_API_KEY="gem-secret-key")
        self.loc("F1", plan="free")
        runs.CALLERS["gemini"] = runs._call_gemini
        with mock.patch.object(runs, "_urlopen", side_effect=RuntimeError("boom gem-secret-key")):
            res = runs.execute_run(self.store.get_location("F1"), "k", D(2026, 12, 2))
        self.assertEqual(self.store.spend_total("2026-12", "F1"), 0)
        self.assertNotIn("gem-secret-key", json.dumps(res))
        self.assertEqual(self.store.history("F1", 5), {})

    def test_gemini_answers_are_stored(self):
        os.environ.update(OPENAI_API_KEY="k", GEMINI_API_KEY="k")
        self.loc("F1", plan="free")
        runs.execute_run(self.store.get_location("F1"), "k", D(2026, 12, 2))
        self.assertEqual(set(self.store.history("F1", 5)), {"openai", "gemini"})


class TestPageCopy(RunsBase):
    def body(self, loc):
        os.environ["GHL_SHARED_SECRET"] = "s3cret"
        os.environ.update(OPENAI_API_KEY="k", GEMINI_API_KEY="k")
        ctx = page.encrypt_context({"userId": "u", "activeLocation": loc}, "s3cret")
        return page.handle_page(type("R", (), {"query": {"context": [ctx]}, "body": b""})())[1].body.decode()

    def test_free_page(self):
        self.loc("F1", plan="free")
        b = self.body("F1")
        self.assertIn("Free plan: ChatGPT and Gemini, 3 prompts, checked every 2 weeks.", b)
        self.assertIn("Pro adds Claude, up to 10 prompts and weekly checks.", b)       # no Perplexity while it has no key (G1)
        os.environ["PERPLEXITY_API_KEY"] = "k"
        self.assertIn("Pro adds Claude and Perplexity, up to 10 prompts and weekly checks.", self.body("F1"))
        self.assertIn("change this app&#x27;s plan in your account&#x27;s app settings", b)
        self.assertEqual(b.count("Pro only"), 2)
        self.assertIn("Gemini answers without live web search", b)
        self.assertNotIn("$", b)                                           # no price and no cost on the page
        self.assertNotIn("Usage this month", b)
        self.assertIn("Run now is available once per day (UTC) and while usage is within limits.", b)

    def test_editor_helper_matches_plan_limit(self):
        self.loc("F1", plan="free")
        b = self.body("F1")
        self.assertIn("One per line, up to 3.", b)
        self.assertNotIn("up to 10.", b)
        self.loc("P1", plan="pro")
        self.assertIn("One per line, up to 10.", self.body("P1"))

    def test_free_save_over_limit_rejected(self):
        self.loc("F1", plan="free")
        ctx = page.encrypt_context({"userId": "u", "activeLocation": "F1"}, "s3cret")
        os.environ["GHL_SHARED_SECRET"] = "s3cret"
        req = lambda n: type("R", (), {"query": {}, "body": json.dumps({"context": ctx, "prompts": [f"p{i}" for i in range(n)]}).encode()})()
        st, r = page.handle_prompts(req(4))
        self.assertEqual(st, 400)
        self.assertIn("up to 3 prompts", r.body.decode())
        self.assertEqual(page.handle_prompts(req(3))[0], 200)

    def test_pro_page_has_no_upgrade_block(self):
        self.loc("P1", plan="pro")
        b = self.body("P1")
        self.assertNotIn("Free plan:", b)
        self.assertNotIn("Pro only", b)

    def test_trial_banner_says_free_after(self):
        self.loc("T1", plan="trial", installed=(datetime.now(timezone.utc) - timedelta(days=3)).isoformat())
        self.assertIn("left, then the Free plan.", self.body("T1"))

    def test_expired_trial_is_free_page(self):
        self.loc("T1", plan="trial", installed="2026-01-01T00:00:00+00:00")
        b = self.body("T1")
        self.assertIn("Free plan:", b)
        self.assertNotIn("Trial:", b)

    def test_page_view_keys(self):
        self.loc("P1", plan="paid")
        v = page.page_view("P1")
        self.assertEqual(v["plan"], "pro")
        self.assertFalse(v["upgrade"])
        self.assertEqual(v["entitlements"]["plan"], "pro")


class TestPlanWebhooks(OAuthCase):
    PRO, FREE = "plan-pro-1", "plan-free-1"

    def setUp(self):
        super().setUp()
        os.environ.update(GHL_PRO_PLAN_IDS=f"{self.PRO}, plan-pro-2", GHL_FREE_PLAN_IDS=self.FREE)
        self.store.save_company_token("co1", "CO-AT", "CO-RT", 10 ** 10)
        self.responses = [("locationToken", 200, {"access_token": "LT", "refresh_token": "LR", "expires_in": 3600})]
        self.n = 0

    def reinstall(self):
        self.wh(type="UNINSTALL")
        self.store.save_company_token("co1", "CO-AT", "CO-RT", 10 ** 10)    # an uninstall drops the company token

    def wh(self, **kw):
        self.n += 1
        p = {"webhookId": f"w{self.n}", "locationId": "loc9", "companyId": "co1", **kw}
        return self.webhook(p)

    def plan(self):
        return self.store.get_location("loc9")["plan"]

    def test_install_pro_free_unknown(self):
        self.assertEqual(self.wh(type="INSTALL", planId=self.PRO, trial={"onTrial": False})[0], 200)
        self.assertEqual(self.plan(), "pro")
        self.reinstall()
        self.wh(type="INSTALL", planId=self.FREE)
        self.assertEqual(self.plan(), "free")
        self.reinstall()
        self.wh(type="INSTALL", planId="something-else", trial={"onTrial": True, "trialDuration": 14})
        self.assertEqual(self.plan(), "trial")
        self.reinstall()
        self.wh(type="INSTALL", planId="plan-pro-2", trial={"onTrial": True})       # listed id wins over the trial flag
        self.assertEqual(self.plan(), "pro")

    def test_plan_change_up_down_unknown_and_replay(self):
        self.wh(type="INSTALL", planId=self.FREE)
        self.assertEqual(self.wh(type="PLAN_CHANGE", currentPlanId=self.FREE, newPlanId=self.PRO)[0], 200)
        self.assertEqual(self.plan(), "pro")
        self.assertEqual(self.wh(type="PLAN_CHANGE", currentPlanId=self.PRO, newPlanId="nope-123")[0], 200)
        self.assertEqual(self.plan(), "pro")                        # unknown id changes nothing
        self.wh(type="PLAN_CHANGE", currentPlanId=self.PRO, newPlanId=self.FREE)
        self.assertEqual(self.plan(), "free")
        for _ in range(3):                                           # replays (same and fresh webhook ids)
            self.wh(type="PLAN_CHANGE", currentPlanId=self.FREE, newPlanId=self.PRO)
            self.assertEqual(self.plan(), "pro")
        p = {"type": "PLAN_CHANGE", "webhookId": "same", "locationId": "loc9", "newPlanId": self.FREE}
        self.webhook(p)
        self.assertEqual(self.webhook(p)[1].get("duplicate"), True)
        self.assertEqual(self.plan(), "free")

    def test_empty_env_never_pro(self):
        os.environ.update(GHL_PRO_PLAN_IDS="", GHL_FREE_PLAN_IDS="")
        self.wh(type="INSTALL", planId="")
        self.wh(type="PLAN_CHANGE", newPlanId="")
        self.wh(type="PLAN_CHANGE", newPlanId=None)
        self.assertEqual(self.plan(), "trial")

    def test_unknown_plan_change_warns_with_id_only(self):
        self.wh(type="INSTALL", planId=self.FREE)
        with self.assertLogs("ghl.oauth", "WARNING") as cm:
            self.wh(type="PLAN_CHANGE", newPlanId="mystery-id")
        self.assertIn("mystery-id", cm.output[0])
        self.assertNotIn("CO-AT", cm.output[0])

    def test_plan_before_install_row_is_applied_at_save(self):
        self.store.delete_company("co1")
        self.wh(type="PLAN_CHANGE", newPlanId=self.PRO)
        self.assertIsNone(self.store.get_location("loc9"))
        self.put("loc9")
        oauth._save_location({"access_token": "a", "refresh_token": "b"}, "loc9", "co1")
        self.assertEqual(self.plan(), "pro")

    def test_set_plan_validates(self):
        self.put("loc9")
        with self.assertRaises(store.StoreError):
            self.store.set_plan("loc9", "gold")
        self.assertFalse(self.store.set_plan("nobody", "pro"))
        self.assertTrue(self.store.set_plan("loc9", "free"))
        self.assertTrue(self.store.set_plan("loc9", "free"))
        self.assertEqual(self.plan(), "free")


if __name__ == "__main__":
    unittest.main()
