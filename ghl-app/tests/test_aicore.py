"""The engine calls go through libs/py/aicore: every model this app uses is priced there, and the request bodies are the ones the
app always sent (openai and anthropic with web search, gemini plain)."""
import io, json, os, sys, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_runs import RunsBase  # noqa: E402
import runs  # noqa: E402
from aicore import client as aicore  # noqa: E402


class TestAicoreUse(RunsBase):
    def test_every_model_in_use_has_a_price_row(self):
        for engine, model in runs.MODELS.items():
            self.assertTrue(aicore.is_priced(engine, model), (engine, model))

    def _sent(self, caller, reply, env):
        seen = {}

        def fake_urlopen(req, timeout=None):
            seen.update(url=req.full_url, body=json.loads(req.data), headers={k.lower(): v for k, v in req.header_items()}, timeout=timeout)
            return io.BytesIO(json.dumps(reply).encode())
        with mock.patch.dict(os.environ, env), mock.patch.object(runs, "_urlopen", fake_urlopen):
            return caller("best plumber in Austin", {"city": "Austin"}), seen

    def test_openai_request_and_answer(self):
        reply = {"output": [{"type": "message", "content": [{"type": "output_text", "text": "1. **A**",
                                                             "annotations": [{"url": "https://a.example"}]}]}]}
        out, seen = self._sent(runs._call_openai, reply, {"OPENAI_API_KEY": "k-openai"})
        self.assertEqual(out, {"text": "1. **A**", "sources": ["https://a.example"]})
        self.assertEqual(seen["url"], "https://api.openai.com/v1/responses")
        self.assertEqual(seen["body"], {"model": "gpt-4o-mini", "input": "best plumber in Austin", "max_output_tokens": 700,
                                        "tools": [{"type": "web_search", "search_context_size": "low",
                                                   "user_location": {"type": "approximate", "country": "US", "city": "Austin"}}]})
        self.assertEqual((seen["headers"]["authorization"], seen["timeout"]), ("Bearer k-openai", 60))
        self.assertIn("user-agent", seen["headers"])

    def test_anthropic_request_and_answer(self):
        reply = {"content": [{"type": "text", "text": "x", "citations": [{"url": "https://c.example"}]}]}
        out, seen = self._sent(runs._call_anthropic, reply, {"ANTHROPIC_API_KEY": "k-anth"})
        self.assertEqual(out, {"text": "x", "sources": ["https://c.example"]})
        self.assertEqual(seen["body"], {"model": "claude-haiku-5-5", "max_tokens": 700, "messages": [{"role": "user", "content": "best plumber in Austin"}],
                                        "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 1}]})
        self.assertEqual(seen["headers"]["anthropic-version"], aicore.ANTHROPIC_VERSION)

    def test_a_failed_call_raises_without_the_key(self):
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "k-openai"}), mock.patch.object(runs, "_urlopen", side_effect=RuntimeError("k-openai")):
            with self.assertRaises(aicore.AiError) as cm:
                runs._call_openai("q", {})
        self.assertNotIn("k-openai", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
