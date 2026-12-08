"""CR-avc-paid-quality-r3 R3-2: Claude blank answers (B1 to B7). Fake opener only: no network, no paid call."""
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

import fake_apis
from aivis import config
from aivis.audit import run_audit
from aivis.jobs import blank_alert_text
from aivis.niches import get_niche
from aivis.order import blank_by_engine, usage_report
from aivis.providers import REGISTRY, BudgetGuard, ProviderError

SEARCH_ONLY = [{"type": "server_tool_use"}, {"type": "web_search_tool_result"}]
USAGE = {"input_tokens": 14000, "output_tokens": 1100, "server_tool_use": {"web_search_requests": 2}}


def reply(blocks, stop, usage=None):
    return fake_apis._Resp(json.dumps({"content": blocks, "stop_reason": stop, "usage": usage or USAGE}).encode())


class Claude:
    """A scripted Anthropic endpoint. `script` is a list of (blocks, stop_reason); the last one repeats."""
    def __init__(self, script, cap=10.0, est=0.05, budget_retry=6, key="FAKE"):
        self.script, self.bodies = list(script), []
        self.env = mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": key, "AIVIS_COST_CLAUDE": str(est)})
        self.env.start()
        self.guard = BudgetGuard(cap)
        self.p = REGISTRY["claude"](budget=self.guard, allow_paid=True, opener=self.opener)
        self.p.retry_budget = budget_retry

    def opener(self, req, timeout=None):
        self.bodies.append(json.loads(req.data))
        i = min(len(self.bodies) - 1, len(self.script) - 1)
        return reply(*self.script[i])

    def close(self):
        self.env.stop()


class ClaudeShape(unittest.TestCase):
    def tearDown(self):
        for c in reversed(getattr(self, "made", [])):
            c.close()

    def claude(self, *a, **k):
        c = Claude(*a, **k)
        self.made = getattr(self, "made", []) + [c]
        return c

    def test_b1_search_only_max_tokens_is_a_blank_with_the_shape_stored(self):
        c = self.claude([(SEARCH_ONLY, "max_tokens")], budget_retry=0)
        a = c.p.ask("q")
        self.assertEqual(a.text, "")
        self.assertEqual(a.usage["stop_reason"], "max_tokens")
        self.assertEqual(a.usage["block_types"], ["server_tool_use", "web_search_tool_result"])
        c2 = self.claude([(SEARCH_ONLY + [{"type": "text", "text": "1. Alpha Dental"}], "end_turn")])
        b = c2.p.ask("q")
        self.assertEqual(b.text, "1. Alpha Dental")
        self.assertEqual(b.usage["stop_reason"], "end_turn")
        self.assertEqual(b.usage["block_types"][-1], "text")
        self.assertNotIn("prior", b.usage)

    def test_b2_max_tokens_default_env_and_invalid(self):
        c = self.claude([([{"type": "text", "text": "x"}], "end_turn")])
        c.p.ask("q")
        self.assertEqual(c.bodies[-1]["max_tokens"], 2048)
        for raw, want in (("3000", 3000), ("1024", 1024), ("4096", 4096), ("512", 2048), ("5000", 2048), ("abc", 2048), ("20.5", 2048), ("", 2048)):
            with mock.patch.dict(os.environ, {"AIVIS_CLAUDE_MAX_TOKENS": raw}):
                c.p.ask("q")
            self.assertEqual(c.bodies[-1]["max_tokens"], want, raw)

    def test_b3_blank_max_tokens_is_retried_once_at_double_and_both_calls_are_logged(self):
        c = self.claude([(SEARCH_ONLY, "max_tokens"), (SEARCH_ONLY + [{"type": "text", "text": "1. Alpha Dental"}], "end_turn")])
        a = c.p.ask("q", run=1)
        self.assertEqual([b["max_tokens"] for b in c.bodies], [2048, 4096])
        self.assertEqual(a.text, "1. Alpha Dental")
        self.assertEqual(a.run, 1)
        self.assertEqual(len(c.bodies), 2)
        one = config.usage_cost("claude", 14000, 1100, 2, c.p.model)
        self.assertAlmostEqual(c.guard.spent, 2 * one, places=6)
        self.assertAlmostEqual(a.usage["cost_usd"], 2 * one, places=6)
        rep = usage_report([(a, [], "x")])
        self.assertEqual([r.get("retry", False) for r in rep["calls"]], [False, True])
        self.assertEqual(rep["total"]["calls"], 2)
        self.assertAlmostEqual(rep["total"]["cost_usd"], 2 * one, places=5)
        self.assertEqual(rep["calls"][0]["stop_reason"], "max_tokens")
        self.assertEqual(rep["calls"][1]["stop_reason"], "end_turn")

    def test_b3_the_retry_doubles_a_larger_limit_up_to_4096(self):
        with mock.patch.dict(os.environ, {"AIVIS_CLAUDE_MAX_TOKENS": "3000"}):
            c = self.claude([(SEARCH_ONLY, "max_tokens"), ([{"type": "text", "text": "ok"}], "end_turn")])
            c.p.ask("q")
        self.assertEqual([b["max_tokens"] for b in c.bodies], [3000, 4096])

    def test_b3_a_missing_stop_reason_with_no_text_is_retried(self):
        c = self.claude([(SEARCH_ONLY, None), ([{"type": "text", "text": "ok"}], "end_turn")])
        self.assertEqual(c.p.ask("q").text, "ok")
        self.assertEqual(len(c.bodies), 2)

    def test_b4_no_retry_for_end_turn_empty(self):
        c = self.claude([(SEARCH_ONLY, "end_turn")])
        a = c.p.ask("q")
        self.assertEqual((a.text, len(c.bodies)), ("", 1))
        self.assertEqual(a.usage["stop_reason"], "end_turn")

    def test_b4_no_retry_when_the_budget_is_used_up(self):
        c = self.claude([(SEARCH_ONLY, "max_tokens")], budget_retry=2)
        for _ in range(4):
            c.p.ask("q")
        self.assertEqual(len(c.bodies), 4 + 2)         # 4 first calls, 2 retries, the rest stay blank

    def test_b4_no_retry_when_the_cap_room_is_short(self):
        one = config.usage_cost("claude", 14000, 1100, 2, "claude-sonnet-5-5")
        c = self.claude([(SEARCH_ONLY, "max_tokens")], cap=one * 2.5, est=one)
        c.p.ask("q")        # first call: room afterwards is 1.5 x a call, under the 2 x rule
        self.assertEqual(len(c.bodies), 1)

    def test_b4_other_engines_are_never_retried(self):
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "F", "GEMINI_API_KEY": "F"}):
            seen = []
            def oa(req, timeout=None):
                seen.append(1)
                return fake_apis._Resp(json.dumps({"status": "incomplete", "output": [], "usage": {"input_tokens": 5, "output_tokens": 5}}).encode())
            p = REGISTRY["openai"](budget=BudgetGuard(5), allow_paid=True, opener=oa)
            a = p.ask("q")
            self.assertEqual((a.text, len(seen), a.usage["finish_reason"]), ("", 1, "incomplete"))
            def ge(req, timeout=None):
                seen.append(1)
                return fake_apis._Resp(json.dumps({"candidates": [{"finishReason": "MAX_TOKENS", "content": {"parts": []},
                                                                   "groundingMetadata": {"webSearchQueries": ["x"]}}],
                                                   "usageMetadata": {"promptTokenCount": 5, "candidatesTokenCount": 5}}).encode())
            g = REGISTRY["gemini"](budget=BudgetGuard(5), allow_paid=True, opener=ge)
            b = g.ask("q")
            self.assertEqual((b.text, len(seen), b.usage["finish_reason"]), ("", 2, "MAX_TOKENS"))

    def test_b5_a_cap_hit_after_a_retry_stops_the_run_and_never_passes_the_cap(self):
        one = config.usage_cost("claude", 14000, 1100, 2, "claude-sonnet-5-5")
        cap = one * 4.2
        c = self.claude([(SEARCH_ONLY, "max_tokens"), ([{"type": "text", "text": "1. Alpha Dental"}], "end_turn")], cap=cap, est=one)
        niche = get_niche("dentist")
        res = run_audit(niche, "Raleigh, NC", "Kizeban Dental", [], [c.p], n_prompts=5, repeats=1, real_cap_usd=cap, records_out=[])
        self.assertIsNotNone(res.stopped)
        self.assertEqual(res.stopped["reason"], "spend_cap")
        self.assertLessEqual(c.guard.spent, cap + 1e-9)
        self.assertGreaterEqual(len(res.records), 1)

    def test_b7_stored_answers_without_the_new_fields_still_load(self):
        from aivis.audit import saved_answer
        a = saved_answer({"provider": "claude", "prompt": "q", "text": "", "mode": "web-search", "citations": []}, "m", {"input_tokens": 1})
        rep = usage_report([(a, [], "x")], include_reused=True)
        self.assertEqual(rep["total"]["calls"], 1)


class BlankLog(unittest.TestCase):
    def test_blank_by_engine_and_alert_text(self):
        from aivis.providers.base import Answer
        recs = [(Answer("claude", "m", "q", "" if i < 14 else "x", [], "w", 0, i), [], "i") for i in range(60)]
        recs += [(Answer("openai", "m", "q", "x", [], "w", 0, i), [], "i") for i in range(60)]
        b = blank_by_engine(recs, ["openai", "claude"], 60)
        self.assertEqual(b["claude"], {"blank": 14, "planned": 60, "share": round(14 / 60, 4)})
        self.assertEqual(b["openai"]["blank"], 0)
        msg = blank_alert_text("ORD-1", b)
        self.assertEqual(msg, "Order ORD-1: empty answers over 10%: claude 14 of 60 (23%)")
        self.assertEqual(blank_alert_text("ORD-1", {"claude": {"blank": 6, "planned": 60, "share": 0.1}}), "")


if __name__ == "__main__":
    unittest.main()
