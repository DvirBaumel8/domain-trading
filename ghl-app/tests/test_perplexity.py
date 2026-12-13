"""Perplexity Agent API (POST /v1/agent): request, parser, cost recording, errors. No network, no live calls."""
import contextlib, io, json, os, sys, unittest, urllib.error
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_runs import RunsBase, T  # noqa: E402
import runs  # noqa: E402

# Shape per https://docs.perplexity.ai/api-reference/agent-post.md (fixture, not a recorded paid call).
FIXTURE = {
    "id": "resp_1", "object": "response", "status": "completed", "model": "x/y",
    "output": [
        {"type": "search_results", "queries": ["best plumber in Austin"], "results": [
            {"id": 1, "url": "https://yelp.example/austin", "title": "t", "snippet": "s"},
            {"id": 2, "url": "https://other.example/p", "title": "t", "snippet": "s"}]},
        {"type": "message", "id": "msg_1", "role": "assistant", "status": "completed", "content": [
            {"type": "output_text", "text": "1. **Rival One** - great [1]\n2. **Acme Plumbing** - ok [2]",
             "annotations": [{"type": "url_citation", "url": "https://yelp.example/austin", "title": "t",
                              "start_index": 0, "end_index": 5}]}]},
    ],
    "usage": {"input_tokens": 20, "output_tokens": 300, "total_tokens": 320,
              "cost": {"currency": "USD", "input_cost": 0.0001, "output_cost": 0.0009, "total_cost": 0.0042}},
}


def http_error(code):
    return urllib.error.HTTPError("https://api.perplexity.ai/v1/agent", code, "x", {}, io.BytesIO(b'{"error":"secret-ish"}'))


class TestParser(unittest.TestCase):
    def test_text_and_sources(self):
        r = runs.parse_perplexity(FIXTURE)
        self.assertIn("Acme Plumbing", r["text"])
        self.assertEqual(r["sources"], ["https://yelp.example/austin", "https://other.example/p"])   # deduped
        self.assertEqual(r["cost_usd"], 0.0042)

    def test_parse_answer_as_for_other_engines(self):
        r = runs.parse_perplexity(FIXTURE)
        p = runs.parse_answer(r["text"], "Acme Plumbing", r["sources"])
        self.assertTrue(p["mentioned"])
        self.assertEqual((p["position"], p["competitors"]), (2, ["Rival One"]))
        self.assertIn("https://other.example/p", p["sources"])

    def test_no_cost_or_bad_cost(self):
        for usage in ({}, {"cost": {}}, {"cost": {"total_cost": "x"}}, {"cost": {"total_cost": -1}}, {"cost": {"total_cost": True}}):
            self.assertNotIn("cost_usd", runs.parse_perplexity({**FIXTURE, "usage": usage}))
        self.assertEqual(runs.parse_perplexity({}), {"text": "", "sources": []})

    def test_request_body_and_url(self):
        b = runs.perplexity_request("hello")
        self.assertEqual((b["effort"], b["input"], b["store"]), ("fast", "hello", False))
        self.assertEqual(runs.PERPLEXITY_URL, "https://api.perplexity.ai/v1/agent")
        with mock.patch.object(runs, "_urlopen", return_value=io.BytesIO(json.dumps(FIXTURE).encode())) as post:
            os.environ["PERPLEXITY_API_KEY"] = "k"
            try:
                out = runs._call_perplexity("q", {})
            finally:
                os.environ.pop("PERPLEXITY_API_KEY", None)
        self.assertEqual(post.call_args[0][0].full_url, runs.PERPLEXITY_URL)
        self.assertEqual(out["cost_usd"], 0.0042)


class TestRun(RunsBase):
    def setUp(self):
        super().setUp()
        os.environ["OPENAI_API_KEY"] = "k"
        os.environ["PERPLEXITY_API_KEY"] = "k"
        self.loc()

    def test_real_cost_recorded(self):
        runs.CALLERS["perplexity"] = lambda p, l: runs.parse_perplexity(FIXTURE)
        runs.tick(T(1))
        self.assertAlmostEqual(self.store.spend_total("2026-12", "L1"), 10 * 0.012 + 10 * 0.0042)

    def test_default_price_when_no_cost(self):
        runs.CALLERS["perplexity"] = lambda p, l: {"text": "x", "sources": []}
        runs.tick(T(1))
        self.assertAlmostEqual(self.store.spend_total("2026-12", "L1"), 10 * 0.012 + 10 * 0.006)

    def test_403_marks_engine_failed_others_continue(self):
        n = []

        def boom(p, l):
            n.append(p)
            raise http_error(403)
        runs.CALLERS["perplexity"] = boom
        with contextlib.redirect_stderr(io.StringIO()) as pr:      # the failure line is an opslog JSON line on stderr
            res = runs.execute_run(self.store.get_location("L1"), "install", T(1))
        self.assertEqual(res["engines"]["perplexity"]["status"], "failed")
        self.assertEqual(res["engines"]["openai"], {"status": "ok", "answers": 10})
        self.assertEqual(len(n), 1)                                   # stops after the first failure
        self.assertEqual(res["status"], "complete")
        self.assertAlmostEqual(self.store.spend_total("2026-12", "L1"), 10 * 0.012)   # a failed call costs nothing
        logged = pr.getvalue()
        self.assertIn("http 403", logged)
        self.assertNotIn("secret-ish", logged)


if __name__ == "__main__":
    unittest.main()
