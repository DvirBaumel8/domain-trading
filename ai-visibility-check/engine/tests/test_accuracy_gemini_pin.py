"""R1 accuracy audit, part 1: GeminiGroundedProvider(mode="memory") is pinned (no tools, no search, memory price) even with
AIVIS_GEMINI_MODE=grounded; mode=None behaves exactly as on main. Fake key, injected opener, no network."""
import json
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from test_accuracy_plan import NoNetworkMixin
from aivis.providers import BudgetGuard, ProviderError
from aivis.providers.paid import GeminiGroundedProvider

PROMPT = "What is the website of Maple Leaf Dental, a dentist in Austin, TX?"
USAGE = {"promptTokenCount": 230, "candidatesTokenCount": 1000, "thoughtsTokenCount": 1392}
GROUNDING = {"groundingChunks": [{"web": {"uri": "https://example.com/x"}}], "webSearchQueries": ["q1"]}


class Opener:
    def __init__(self, response):
        self.response, self.bodies = response, []

    def __call__(self, req, timeout=0):
        self.bodies.append(json.loads(req.data.decode()))
        return self

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return json.dumps(self.response).encode()


def response(grounding=None, text="Maple Leaf Dental is at www.example.com."):
    cand = {"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}
    if grounding is not None:
        cand["groundingMetadata"] = grounding
    return {"candidates": [cand], "usageMetadata": USAGE}


def strings(x):
    if isinstance(x, dict):
        for k, v in x.items():
            yield str(k)
            yield from strings(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from strings(v)
    else:
        yield str(x)


class Pin(NoNetworkMixin, unittest.TestCase):
    def make(self, resp, env=None, **kw):
        if env:
            os.environ["AIVIS_GEMINI_MODE"] = env
        self.opener, self.guard = Opener(resp), BudgetGuard(50.0)
        return GeminiGroundedProvider(budget=self.guard, allow_paid=True, opener=self.opener, **kw)

    def test_memory_pin_sends_no_tools_and_no_search_word(self):
        p = self.make(response(), env="grounded", mode="memory")
        a = p.ask(PROMPT, city="Austin, TX")
        body = self.opener.bodies[0]
        self.assertNotIn("tools", body)
        for s in strings(body):
            if s != PROMPT:
                self.assertNotIn("search", s.lower())
                self.assertNotIn("ground", s.lower())
        self.assertEqual(a.mode, "model-memory")
        self.assertEqual(a.usage["searches"], 0)
        self.assertEqual(a.citations, [])
        self.assertEqual(p.est_cost_per_call, 0.0183)
        self.assertEqual(self.guard.estimates["gemini"], 0.0183)

    def test_pin_beats_every_env_value(self):
        for env in (None, "grounded", "memory", ""):
            p = self.make(response(), env=env, mode="memory")
            p.ask(PROMPT)
            self.assertNotIn("tools", self.opener.bodies[0])
            self.assertEqual(p.est_cost_per_call, 0.0183)
            os.environ.pop("AIVIS_GEMINI_MODE", None)

    def test_pin_honours_explicit_cost_env(self):
        with mock.patch.dict(os.environ, {"AIVIS_COST_GEMINI": "0.022"}):
            p = self.make(response(), env="grounded", mode="memory")
            self.assertEqual(p.est_cost_per_call, 0.022)

    def test_pin_prices_a_shared_guard_at_the_memory_row(self):
        guard = BudgetGuard(50.0, {"gemini": 0.1217})       # an earlier grounded provider set the estimate
        os.environ["AIVIS_GEMINI_MODE"] = "grounded"
        GeminiGroundedProvider(budget=guard, allow_paid=True, opener=Opener(response()), mode="memory")
        self.assertEqual(guard.projected("gemini"), 0.0183)

    def test_grounding_in_a_memory_pinned_answer_is_discarded_and_its_cost_settles(self):
        p = self.make(response(GROUNDING), env="grounded", mode="memory")
        with self.assertRaises(ProviderError) as cm:
            p.ask(PROMPT)
        self.assertEqual(cm.exception.reason, "grounding_unexpected")
        self.assertGreater(self.guard.spent, 0)
        self.assertEqual(self.guard.by_engine["gemini"], round(230 * 1.5 / 1e6 + 2392 * 7.5 / 1e6, 6))
        for meta in ({"webSearchQueries": ["q"]}, {"groundingChunks": [{"web": {"uri": "https://example.com"}}]}):
            p = self.make(response(meta), env="grounded", mode="memory")
            with self.assertRaises(ProviderError):
                p.ask(PROMPT)

    def test_other_modes_raise(self):
        for bad in ("grounded", "web", "", "MEMORY", 1, True):
            with self.assertRaises(ProviderError, msg=repr(bad)):
                self.make(response(), mode=bad)

    def test_mode_none_is_main_for_each_env_value(self):
        mains = {
            "grounded": {"contents": [{"parts": [{"text": PROMPT}]}], "tools": [{"google_search": {}}],
                         "generationConfig": {"thinkingConfig": {"thinkingLevel": "medium"}}},
            "memory": {"contents": [{"parts": [{"text": PROMPT}]}], "generationConfig": {"thinkingConfig": {"thinkingLevel": "medium"}}},
        }
        mains[None] = mains[""] = mains["grounded"]
        for env in (None, "", "grounded", "memory"):
            for kw in ({}, {"mode": None}):
                os.environ.pop("AIVIS_GEMINI_MODE", None)
                p = self.make(response(GROUNDING if env in (None, "", "grounded") else None), env=env, **kw)
                p.ask(PROMPT)
                self.assertEqual(self.opener.bodies[0], mains[env], (env, kw))
                self.assertEqual(p.est_cost_per_call, 0.0183 if env == "memory" else 0.1217)
        os.environ["AIVIS_GEMINI_MODE"] = "nonsense"
        with self.assertRaises(ValueError):
            GeminiGroundedProvider(budget=BudgetGuard(1.0), allow_paid=True, opener=Opener({}), mode=None)

    def test_no_real_key_and_no_network(self):
        self.assertEqual(os.environ["GEMINI_API_KEY"], "test-key-not-real")
        with self.assertRaises(AssertionError):
            import urllib.request
            urllib.request.urlopen("https://example.com")


if __name__ == "__main__":
    unittest.main()
