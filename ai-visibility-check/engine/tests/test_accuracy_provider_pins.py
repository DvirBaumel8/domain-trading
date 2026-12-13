"""R1 accuracy audit, part 1: the request body, URL and headers of the OpenAI, Gemini (grounded and memory) and Claude
providers equal frozen fixtures captured from main (git worktree of origin/main, 12 Dec 2026). The PR changes none of them.
Also: the no-leaks check (the accuracy package imports no network module). Fake keys, injected opener, no network."""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

from test_accuracy_plan import NoNetworkMixin, load
from aivis.providers import BudgetGuard
from aivis.providers.paid import ClaudeWebSearchProvider, GeminiGroundedProvider, OpenAIWebSearchProvider

PKG = os.path.join(HERE, "..", "aivis", "accuracy")


class Opener:
    def __init__(self):
        self.req = None

    def __call__(self, req, timeout=0):
        self.req = req
        return self

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return json.dumps({"output": [], "candidates": [{"content": {"parts": [{"text": "x"}]},
                          "groundingMetadata": {"webSearchQueries": ["q"]}}], "content": [{"type": "text", "text": "x"}],
                          "usage": {"input_tokens": 10, "output_tokens": 10},
                          "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 10}}).encode()


class Pins(NoNetworkMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        os.environ.update(OPENAI_API_KEY="test-key-not-real", ANTHROPIC_API_KEY="test-key-not-real")
        for k in ("AIVIS_THINKING", "AIVIS_GEMINI_THINKING", "AIVIS_MODEL_OPENAI", "AIVIS_MODEL_GEMINI", "AIVIS_MODEL_CLAUDE",
                  "AIVIS_CLAUDE_MAX_TOKENS"):
            os.environ.pop(k, None)
        self.pins = load("provider_requests_main.json")

    def capture(self, cls, gemini_env=None):
        if gemini_env:
            os.environ["AIVIS_GEMINI_MODE"] = gemini_env
        op = Opener()
        p = cls(budget=BudgetGuard(50.0), allow_paid=True, opener=op)
        try:
            p.ask(self.pins["_prompt"], city="Austin, TX")
        except Exception:
            pass
        r = op.req
        headers = {k.lower(): ("<KEY>" if "key" in k.lower() or "authorization" in k.lower() else v) for k, v in r.header_items()}
        return {"url": r.full_url, "method": r.get_method(), "headers": headers, "body": json.loads(r.data.decode()),
                "est_cost_per_call": p.est_cost_per_call}

    def test_openai(self):
        self.assertEqual(self.capture(OpenAIWebSearchProvider), self.pins["openai"])

    def test_gemini_grounded_default(self):
        self.assertEqual(self.capture(GeminiGroundedProvider), self.pins["gemini_grounded"])
        self.assertIn("tools", self.pins["gemini_grounded"]["body"])

    def test_gemini_memory(self):
        self.assertEqual(self.capture(GeminiGroundedProvider, "memory"), self.pins["gemini_memory"])
        self.assertNotIn("tools", self.pins["gemini_memory"]["body"])

    def test_claude(self):
        self.assertEqual(self.capture(ClaudeWebSearchProvider), self.pins["claude"])

    def test_fixture_holds_no_key(self):
        text = json.dumps(self.pins)
        self.assertNotIn("test-key-not-real", text)
        self.assertNotRegex(text, r"sk-[A-Za-z0-9]{10}|AIza[0-9A-Za-z_-]{10}")


class NoLeaks(NoNetworkMixin, unittest.TestCase):
    def test_package_imports_no_network_module(self):
        found = []
        for name in sorted(os.listdir(PKG)):
            if name.endswith(".py"):
                src = open(os.path.join(PKG, name), encoding="utf-8").read()
                for m in re.finditer(r"^\s*(?:import|from)\s+(urllib|socket|http|subprocess|requests|ssl)\b", src, re.M):
                    found.append((name, m.group(0).strip()))
                for word in ("urlopen", "create_connection", "Popen", "os.system"):
                    if word in src:
                        found.append((name, word))
        self.assertEqual(found, [])

    def test_package_has_no_key_and_no_env_read_of_a_key(self):
        for name in os.listdir(PKG):
            if name.endswith(".py"):
                src = open(os.path.join(PKG, name), encoding="utf-8").read()
                self.assertNotRegex(src, r"API_KEY|sk-[A-Za-z0-9]{8}|AIza[0-9A-Za-z_-]{8}|os\.environ")

    def test_nothing_on_the_server_imports_the_package(self):
        """PART 2 added the hooks: only server.py, delivery.py and testmode.py
        (and accuracy_purge.py, if it ever does) may import aivis.accuracy."""
        allowed = {"server.py", "delivery.py", "testmode.py", "accuracy_purge.py"}
        site = os.path.join(HERE, "..", "..", "site")
        for name in os.listdir(site):
            if name.endswith(".py") and name not in allowed:
                self.assertNotIn("aivis.accuracy", open(os.path.join(site, name), encoding="utf-8").read(), name)
        for name in ("order.py", "jobs.py", "report.py", "report_pro.py", "report_parts.py", "report_pdf.py"):
            self.assertNotIn("accuracy", open(os.path.join(HERE, "..", "aivis", name), encoding="utf-8").read(), name)


if __name__ == "__main__":
    unittest.main()
