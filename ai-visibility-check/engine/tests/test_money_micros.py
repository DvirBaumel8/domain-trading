"""Money is held in whole micro-dollars: many small costs sum exactly, and every cap is exact at its boundary.
Also: the provider adapters ride aicore (prices from models.json, errors carry no key or body)."""
import io
import json
import os
import unittest
import urllib.error
from unittest import mock

from aivis import config, free_caps, money
from aivis.order import usage_report
from aivis.providers import BudgetGuard, Answer, ProviderError
from aivis.providers.paid import ClaudeWebSearchProvider, OpenAIWebSearchProvider
from aicore import client as ai      # after aivis: importing aivis puts libs/py (or /app) on the path

NOW = 1_780_000_000.0                      # 2026-05-28: a 31-day month


class MoneyHelpers(unittest.TestCase):
    def test_comparisons_are_at_micro_precision_with_no_fudge(self):
        self.assertTrue(money.ge(0.3, 0.1 + 0.2))           # 0.1 + 0.2 == 0.30000000000000004 in floats
        self.assertFalse(money.gt(0.1 + 0.2, 0.3))
        self.assertTrue(money.gt(0.000001, 0.0))
        self.assertTrue(money.lt(0.0, 0.000001))              # one micro is a difference (the old 1e-9 fudge hid it)
        self.assertEqual(money.add(0.1, 0.2), 0.3)
        self.assertEqual(money.total_micros([0.0183] * 1000), 18_300_000)

    def test_pilot_ratio_is_exact_at_1_2(self):
        self.assertFalse(money.over_ratio(0.0600, 0.0500, 1.2))   # exactly 1.2 x: allowed
        self.assertTrue(money.over_ratio(0.060001, 0.0500, 1.2))  # one micro over


class GuardIsExact(unittest.TestCase):
    def test_many_small_settles_sum_exactly(self):
        g = BudgetGuard(1000.0, {"openai": 0.0001})
        for _ in range(100_000):
            g.settle("openai", 0.0001)
        self.assertEqual((g.spent_micros, g.spent, g.by_engine["openai"]), (10_000_000, 10.0, 10.0))

    def test_reserve_passes_exactly_at_the_cap_and_refuses_one_micro_over(self):
        g = BudgetGuard(0.0300, {"openai": 0.0100})
        g.settle("openai", 0.0100)
        g.settle("openai", 0.0100)
        g.reserve("openai")                                   # 0.02 + 0.01 == 0.03: allowed
        g.settle("claude", 0.000001, measured=False)
        with self.assertRaises(ProviderError) as cm:
            g.reserve("openai")                               # 0.020001 + 0.01 > 0.03
        self.assertEqual((cm.exception.reason, cm.exception.details["next"]), ("spend_cap", 0.01))

    def test_charge_is_exact_at_the_cap(self):
        g = BudgetGuard(0.3)
        g.charge(0.1)
        g.charge(0.2)                                         # 0.1 + 0.2 != 0.3 in floats; here it is exactly the cap
        self.assertEqual(g.room_micros, 0)
        with self.assertRaises(ProviderError):
            g.charge(0.000001)
        g.refund(0.3)
        self.assertEqual(g.spent, 0.0)

    def test_estimate_and_largest_call_are_micros(self):
        g = BudgetGuard(1.0, {"gemini": 0.0183})
        self.assertEqual(g.projected_micros("gemini"), 18_300)
        g.settle("gemini", 0.0251)
        self.assertEqual((g.projected("gemini"), g.max_call["gemini"]), (0.0251, 0.0251))


class LedgerIsExact(unittest.TestCase):
    def led(self, cap, **kw):
        saved = {}
        led = free_caps.CapLedger(caps={"gemini": cap}, clock=lambda: NOW, save=lambda p, m, rec: saved.__setitem__((p, m), rec),
                                  daily_max=10 ** 6, daily_caps={"gemini": 10 ** 6}, **kw)
        return led, saved

    def test_a_hundred_thousand_micro_calls_sum_exactly(self):
        led, saved = self.led(10.0)
        for _ in range(100_000):
            self.assertTrue(led.try_reserve("gemini", 0.000001))
        self.assertEqual((led.spent_micros("gemini"), led.spent("gemini")), (100_000, 0.1))
        led.flush()
        rec = saved[("gemini", free_caps.month_key(NOW))]
        self.assertEqual(rec["spent_usd"], 0.1)                # the stored record keeps its USD field, nothing new
        self.assertNotIn("spent_micros", rec)
        self.assertEqual(list(rec), ["provider", "month", "calls", "searches", "input_tokens", "output_tokens", "spent_usd", "alerted"])

    def test_monthly_cap_is_exact_at_the_boundary(self):
        led, _ = self.led(0.3)
        self.assertTrue(led.try_reserve("gemini", 0.1))
        self.assertTrue(led.try_reserve("gemini", 0.2))        # 0.1 + 0.2 == the cap
        self.assertEqual(led.remaining("gemini"), 0.0)
        self.assertFalse(led.try_reserve("gemini", 0.000001))  # one micro over
        self.assertTrue(led.can_afford("gemini", 0.0))
        self.assertFalse(led.can_afford("gemini", 0.000001))

    def test_settle_and_release_move_whole_micros(self):
        led, _ = self.led(1.0)
        self.assertTrue(led.try_reserve("gemini", 0.0183))
        led.settle("gemini", 0.0183, 0.0121)
        self.assertEqual(led.spent_micros("gemini"), 12_100)
        self.assertTrue(led.try_reserve("gemini", 0.0100))
        led.release("gemini", 0.0100)
        self.assertEqual(led.spent_micros("gemini"), 12_100)

    def test_daily_slice_is_the_monthly_cap_over_the_days_exactly(self):
        saved = {}
        led = free_caps.CapLedger(caps={"gemini": 3.10}, clock=lambda: NOW, daily_max=10 ** 6,    # 31 days: 0.10 a day
                                  save=lambda p, m, rec: saved.__setitem__((p, m), rec))
        self.assertTrue(led.try_reserve("gemini", 0.0999))
        self.assertTrue(led.daily_room("gemini", 0.0001))      # 0.0999 + 0.0001 == 0.10: fits
        self.assertFalse(led.daily_room("gemini", 0.000101))
        self.assertTrue(led.try_reserve("gemini", 0.0001))
        self.assertEqual(led.reserve_reason("gemini", 0.000001), "daily_cap_reached")


class UsageReportIsExact(unittest.TestCase):
    def test_per_call_costs_sum_to_the_micro(self):
        recs = []
        for i in range(3000):
            a = Answer("claude", "m", f"q{i}", "t", usage={"input_tokens": 1, "output_tokens": 1, "searches": 0,
                                                          "cost_usd": 0.000007, "measured": True})
            recs.append((a, [], ""))
        u = usage_report(recs)
        self.assertEqual((u["by_engine"]["claude"]["cost_usd"], u["total"]["cost_usd"]), (0.021, 0.021))
        self.assertEqual(len(u["calls"]), 3000)


class AdaptersRideAicore(unittest.TestCase):
    def test_every_default_model_and_candidate_is_priced_in_models_json(self):
        for engine, model in config.DEFAULT_MODELS.items():
            self.assertTrue(ai.is_priced(config.PROVIDER_OF[engine], model), (engine, model))
            self.assertEqual(config.usage_cost(engine, 1_000_000, 0, 0, model), config.rates_for(engine, model)["in"])

    def test_an_unpriced_model_is_priced_at_the_default_model_never_zero(self):
        self.assertEqual(config.rates_for("openai", "gpt-9-unlisted"), config.rates_for("openai", config.DEFAULT_MODELS["openai"]))
        self.assertGreater(config.usage_cost("claude", 1000, 1000, 1, "nope"), 0)

    def test_env_rate_overrides_still_win(self):
        with mock.patch.dict(os.environ, {"AIVIS_RATE_GEMINI_OUT": "9"}):
            self.assertEqual(config.usage_cost("gemini", 0, 1_000_000, 0, "gemini-4-hydrogen"), 9.0)

    def test_one_formula_for_provider_and_aicore(self):
        self.assertEqual(config.usage_cost("openai", 20691, 573, 3, "gpt-6.2-sol"),
                         ai.cost("openai", "gpt-6.2-sol", ai.Usage(20691, 573, 3, True)))

    @mock.patch.dict(os.environ, {"OPENAI_API_KEY": "sk-SECRET-KEY", "ANTHROPIC_API_KEY": "sk-SECRET-KEY"})
    def test_errors_name_a_class_or_status_and_never_a_key_or_body(self):
        def failing(exc):
            def op(req, timeout=0):
                raise exc
            return op
        for exc, want in ((urllib.error.HTTPError("https://x/?key=sk-SECRET-KEY", 500, "bad sk-SECRET-KEY", {}, io.BytesIO(b"sk-SECRET-KEY")),
                           "openai call failed: HTTPError HTTP 500"),
                          (TimeoutError("sk-SECRET-KEY"), "openai call failed: TimeoutError")):
            g = BudgetGuard(5.0)
            p = OpenAIWebSearchProvider(budget=g, allow_paid=True, opener=failing(exc))
            with self.assertRaises(ProviderError) as cm:
                p.ask("q")
            self.assertEqual(str(cm.exception), want)
            self.assertIsNone(cm.exception.__cause__)

    @mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-k"})
    def test_request_is_the_aicore_request_and_cost_is_the_models_json_cost(self):
        seen = {}

        class R:
            def read(self):
                return json.dumps({"content": [{"type": "text", "text": "a", "citations": [{"url": "https://a.example/1"}] * 2}],
                                   "stop_reason": "end_turn",
                                   "usage": {"input_tokens": 1000, "output_tokens": 200, "server_tool_use": {"web_search_requests": 2}}}).encode()

            def close(self):
                pass

        def opener(req, timeout=0):
            seen.update(url=req.full_url, body=json.loads(req.data), headers={k.lower(): v for k, v in req.header_items()}, timeout=timeout)
            return R()
        g = BudgetGuard(5.0)
        p = ClaudeWebSearchProvider(budget=g, allow_paid=True, opener=opener)
        a = p.ask("q")
        built = ai.build_request("anthropic", p.model, "q", key="sk-k", max_tokens=config.claude_max_tokens(),
                                 search={"max_uses": config.CLAUDE_WEB_SEARCH_MAX_USES})
        self.assertEqual((seen["url"], seen["body"], seen["timeout"]), (built.url, built.body, 90))
        self.assertEqual(seen["headers"]["x-api-key"], "sk-k")
        want = ai.cost("anthropic", p.model, ai.Usage(1000, 200, 2, True))
        self.assertEqual((a.usage["cost_usd"], g.spent_micros), (want, money.micros(want)))
        self.assertEqual(a.citations, ["https://a.example/1"] * 2)        # repeats kept: the report counts citations per host


if __name__ == "__main__":
    unittest.main()
