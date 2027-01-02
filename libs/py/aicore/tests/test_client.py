import io, json, os, unittest, urllib.error
from unittest import mock

from aicore import client as c

FIX = os.path.join(os.path.dirname(__file__), "fixtures")


def fx(name):
    with open(os.path.join(FIX, name + ".json")) as f:
        return json.load(f)


class FakeResp:
    def __init__(self, data):
        self.raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.closed = False

    def read(self):
        return self.raw

    def close(self):
        self.closed = True


class FakeOpener:
    """Plays one outcome per call: a dict or bytes (200), an int (HTTP status), or an Exception instance (raised)."""
    def __init__(self, *outcomes, retry_after=None):
        self.outcomes, self.requests, self.retry_after = list(outcomes), [], retry_after

    def __call__(self, req, timeout=None):
        self.requests.append({"url": req.full_url, "headers": {k.lower(): v for k, v in req.header_items()},
                              "body": json.loads(req.data), "timeout": timeout})
        o = self.outcomes.pop(0) if len(self.outcomes) > 1 else self.outcomes[0]
        if isinstance(o, Exception):
            raise o
        if isinstance(o, int):
            hdrs = {"Retry-After": self.retry_after} if self.retry_after else {}
            raise urllib.error.HTTPError("https://x.example/?key=SECRET", o, "err SECRET", hdrs, io.BytesIO(b"body SECRET"))
        return FakeResp(o)


class TestBuild(unittest.TestCase):
    def test_openai_search_body(self):
        r = c.build_request("openai", "gpt-6-luna", "q", key="K", max_tokens=700,
                            search={"context_size": "low", "location": {"country": "US", "city": "Austin"}})
        self.assertEqual(r.url, "https://api.openai.com/v1/responses")
        self.assertEqual(r.headers["Authorization"], "Bearer K")
        self.assertEqual(r.body, {"model": "gpt-6-luna", "input": "q", "max_output_tokens": 700,
                                  "tools": [{"type": "web_search", "search_context_size": "low",
                                             "user_location": {"type": "approximate", "country": "US", "city": "Austin"}}]})

    def test_openai_max_tool_calls_and_extra(self):
        r = c.build_request("openai", "gpt-6-luna", "q", key="K", search={"max_uses": 1}, system="S", extra={"text": {"x": 1}})
        self.assertEqual(r.body, {"model": "gpt-6-luna", "input": "q", "instructions": "S", "tools": [{"type": "web_search"}],
                                  "max_tool_calls": 1, "text": {"x": 1}})

    def test_anthropic_body_and_the_one_version_header(self):
        r = c.build_request("anthropic", "claude-sonnet-5-5", "q", key="K", max_tokens=2048, search={"max_uses": 2})
        self.assertEqual(r.headers, {"x-api-key": "K", "anthropic-version": c.ANTHROPIC_VERSION, "content-type": "application/json"})
        self.assertEqual(c.ANTHROPIC_VERSION, "2023-06-01")
        self.assertEqual(r.body["tools"], [{"type": "web_search_20250305", "name": "web_search", "max_uses": 2}])
        self.assertEqual((r.body["max_tokens"], r.body["messages"]), (2048, [{"role": "user", "content": "q"}]))

    def test_anthropic_defaults_max_tokens_and_location(self):
        r = c.build_request("anthropic", "claude-haiku-5-5", "q", key="K", search=True)
        self.assertEqual(r.body["max_tokens"], c.DEFAULT_ANTHROPIC_MAX_TOKENS)
        self.assertEqual(r.body["tools"][0]["max_uses"], 1)
        r = c.build_request("anthropic", "claude-haiku-5-5", "q", key="K", search={"location": {"city": "Austin", "country": "US"}})
        self.assertEqual(r.body["tools"][0]["user_location"], {"type": "approximate", "city": "Austin", "country": "US"})

    def test_gemini_memory_has_no_tools_and_key_only_in_header(self):
        r = c.build_request("gemini", "gemini-x/../y", "q", key="K", thinking="medium")
        self.assertNotIn("tools", r.body)
        self.assertEqual(r.body["generationConfig"], {"thinkingConfig": {"thinkingLevel": "medium"}})
        self.assertEqual(r.headers["x-goog-api-key"], "K")
        self.assertNotIn("K", r.url.replace("generativelanguage", ""))
        self.assertNotIn("/../", r.url)
        self.assertNotIn("generationConfig", c.build_request("gemini", "m", "q", key="K").body)

    def test_gemini_search_system_json(self):
        r = c.build_request("gemini", "gemini-3.5-flash-lite", "q", key="K", search=True, system="S", json_mode=True, max_tokens=700)
        self.assertEqual(r.body, {"contents": [{"role": "user", "parts": [{"text": "q"}]}], "tools": [{"google_search": {}}],
                                  "systemInstruction": {"parts": [{"text": "S"}]},
                                  "generationConfig": {"maxOutputTokens": 700, "responseMimeType": "application/json"}})

    def test_perplexity_body(self):
        r = c.build_request("perplexity", "fast", "q", key="K", max_tokens=700)
        self.assertEqual(r.url, "https://api.perplexity.ai/v1/agent")
        self.assertEqual(r.body, {"effort": "fast", "input": "q", "store": False, "max_output_tokens": 700})

    def test_openai_chat_json_mode(self):
        r = c.build_request("openai_chat", "gpt-6-luna", "q", key="K", system="S", json_mode=True)
        self.assertEqual(r.body, {"model": "gpt-6-luna", "response_format": {"type": "json_object"},
                                  "messages": [{"role": "system", "content": "S"}, {"role": "user", "content": "q"}]})

    def test_unknown_provider(self):
        with self.assertRaises(c.PermanentError):
            c.build_request("nope", "m", "q", key="K")


class TestParse(unittest.TestCase):
    def test_openai(self):
        r = c.parse_response("openai", "gpt-6-luna", fx("openai"))
        self.assertEqual(r.text, "1. **Acme Plumbing**\n2. **Rival**")
        self.assertEqual(r.parts[0], "1. **Acme Plumbing**\n")
        self.assertEqual(r.sources, ["https://acme.example/a", "https://rival.example"])
        self.assertEqual((r.usage.input_tokens, r.usage.output_tokens, r.usage.searches, r.usage.measured), (20000, 500, 2, True))
        self.assertTrue(r.search_used)
        self.assertEqual(r.cost, round(20000 * 0.10 / 1e6 + 500 * 0.50 / 1e6 + 2 * 10 / 1000, 6))
        self.assertEqual(r.stop_reason, "completed")

    def test_anthropic_priced_like_the_audit_app(self):
        r = c.parse_response("anthropic", "claude-sonnet-5-5", fx("anthropic"))
        self.assertEqual(r.text, "Let me search.Acme is good.")
        self.assertEqual(r.sources, ["https://acme.example"])
        self.assertEqual(r.usage.searches, 2)
        self.assertAlmostEqual(r.cost, 15000 * 2 / 1e6 + 1000 * 10 / 1e6 + 2 * 10 / 1000, 6)
        self.assertTrue(r.search_used)

    def test_anthropic_empty_max_tokens(self):
        r = c.parse_response("anthropic", "claude-sonnet-5-5", fx("anthropic_max_tokens"))
        self.assertEqual((r.text, r.stop_reason, r.search_used), ("", "max_tokens", True))

    def test_gemini_memory_drops_thought_parts_and_bills_thinking_as_output(self):
        r = c.parse_response("gemini", "gemini-4-hydrogen", fx("gemini_memory"))
        self.assertEqual(r.text, "1. **Acme** and more")
        self.assertFalse(r.grounded)
        self.assertEqual((r.usage.input_tokens, r.usage.output_tokens, r.usage.searches), (230, 1500, 0))
        self.assertAlmostEqual(r.cost, 230 * 1.5 / 1e6 + 1500 * 7.5 / 1e6, 6)

    def test_gemini_grounded(self):
        r = c.parse_response("gemini", "gemini-4-hydrogen", fx("gemini_grounded"))
        self.assertTrue(r.grounded and r.search_used)
        self.assertEqual(r.sources, ["https://vertexaisearch.example/r/1", "https://vertexaisearch.example/r/2"])
        self.assertEqual((r.usage.searches, len(r.grounding_chunks), len(r.grounding_queries)), (2, 2, 2))
        self.assertAlmostEqual(r.cost, 231 * 1.5 / 1e6 + 2426 * 7.5 / 1e6 + 2 * 14 / 1000, 5)

    def test_gemini_grounding_without_the_tool_bills_no_search_fee(self):
        r = c.parse_response("gemini", "gemini-4-hydrogen", fx("gemini_grounded"), search_ordered=False)
        self.assertTrue(r.grounded)
        self.assertEqual(r.usage.searches, 0)
        self.assertAlmostEqual(r.cost, 231 * 1.5 / 1e6 + 2426 * 7.5 / 1e6, 5)
        r = self.ask_gemini_memory()
        self.assertEqual(r.usage.searches, 0)

    def ask_gemini_memory(self):
        op = FakeOpener(fx("gemini_grounded"))
        return c.ask("gemini", "gemini-4-hydrogen", "q", key="K", opener=op, retries=0)

    def test_perplexity_reported_cost_wins(self):
        r = c.parse_response("perplexity", "fast", fx("perplexity"))
        self.assertEqual(r.text, "Acme is top.")
        self.assertEqual(r.sources, ["https://s.example/1", "https://acme.example"])
        self.assertEqual((r.reported_cost, r.cost), (0.0042, 0.0042))

    def test_perplexity_bad_cost_is_ignored(self):
        for usage in ({}, {"cost": {}}, {"cost": {"total_cost": "x"}}, {"cost": {"total_cost": -1}}, {"cost": {"total_cost": True}}):
            r = c.parse_response("perplexity", "fast", {**fx("perplexity"), "usage": usage})
            self.assertIsNone(r.reported_cost)
            self.assertIsNone(r.cost)
        self.assertEqual(c.parse_response("perplexity", "fast", {}).text, "")

    def test_openai_chat(self):
        r = c.parse_response("openai_chat", "gpt-6-luna", fx("openai_chat"))
        self.assertEqual(r.text, '{"summary":"hi"}')
        self.assertAlmostEqual(r.cost, 1000 * 0.10 / 1e6 + 200 * 0.50 / 1e6, 8)

    def test_meta_uses_the_responses_wire_at_its_own_host_and_price(self):
        req = c.build_request("meta", "muse-spark-1.3", "q", key="K", search={"location": {"country": "US"}, "max_uses": 6})
        self.assertEqual((req.url, req.headers["Authorization"]), ("https://api.meta.ai/v1/responses", "Bearer K"))
        self.assertEqual(req.body, {"model": "muse-spark-1.3", "input": "q", "max_tool_calls": 6,
                                    "tools": [{"type": "web_search", "user_location": {"type": "approximate", "country": "US"}}]})
        r = c.parse_response("meta", "muse-spark-1.3", {"output": [{"type": "web_search_call"}, {"type": "message", "content": [
            {"type": "output_text", "text": "x", "annotations": [{"type": "url_citation", "url": "https://a.example/"}]}]}],
            "usage": {"input_tokens": 1000, "output_tokens": 200}})
        self.assertEqual((r.text, r.sources, r.usage.searches), ("x", ["https://a.example/"], 1))
        self.assertAlmostEqual(r.cost, 1000 * 1.25 / 1e6 + 200 * 4.25 / 1e6 + 0.0025, 6)

    def test_missing_usage_is_unmeasured_and_cost_none(self):
        r = c.parse_response("anthropic", "claude-sonnet-5-5", {"content": [{"type": "text", "text": "x"}], "usage": {"input_tokens": True}})
        self.assertEqual((r.text, r.usage.measured, r.cost), ("x", False, None))

    def test_odd_shapes_never_crash(self):
        for p in c.PROVIDERS:
            for d in ({}, {"output": "x", "content": 5, "candidates": [None], "choices": "x"}):
                c.parse_response(p, "gpt-6-luna" if p.startswith("openai") else {"anthropic": "claude-haiku-5-5", "gemini": "gemini-4-hydrogen", "perplexity": "fast", "meta": "muse-spark-1.3"}[p], d)
        with self.assertRaises(c.PermanentError):
            c.parse_response("openai", "gpt-6-luna", [])

    def test_unpriced_model_parses_with_no_cost(self):
        r = c.parse_response("openai", "gpt-future", fx("openai"))
        self.assertEqual((r.text[:3], r.cost), ("1. ", None))


class TestPrices(unittest.TestCase):
    def test_every_row_is_complete_and_sourced(self):
        for prov, p in c.table()["providers"].items():
            for model, row in p["models"].items():
                self.assertTrue({"in", "out", "search", "source"} <= set(row), (prov, model))
                self.assertTrue(all(isinstance(row[k], (int, float)) and row[k] >= 0 for k in ("in", "out", "search")), (prov, model))
        self.assertIn("OUTDATED", c.rates("openai", "gpt-4o-mini")["notes"])

    def test_alias_and_unknown(self):
        self.assertEqual(c.rates("openai_chat", "gpt-6-luna"), c.rates("openai", "gpt-6-luna"))
        with self.assertRaises(c.UnknownModel):
            c.rates("openai", "gpt-9")
        self.assertFalse(c.is_priced("gemini", "nope"))

    def test_every_model_avc_selects_by_default_is_priced(self):
        path = os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "ai-visibility-check", "engine", "aivis", "config.py")
        if not os.path.exists(path):
            self.skipTest("engine config not checked out")
        import importlib.util
        spec = importlib.util.spec_from_file_location("avc_config_for_aicore_check", path)
        eng = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(eng)
        for engine, model in eng.DEFAULT_MODELS.items():
            self.assertTrue(c.is_priced(eng.PROVIDER_OF[engine], model), (engine, model))


class TestAsk(unittest.TestCase):
    def ask(self, opener, provider="anthropic", model="claude-sonnet-5-5", **kw):
        kw.setdefault("sleep", lambda s: None)
        return c.ask(provider, model, "q", key="SECRET-KEY", opener=opener, **kw)

    def test_happy_path_sends_once_with_timeout_and_closes(self):
        op = FakeOpener(fx("anthropic"))
        r = self.ask(op, timeout=25, search={"max_uses": 2}, max_tokens=2048)
        self.assertEqual(len(op.requests), 1)
        self.assertEqual(op.requests[0]["timeout"], 25)
        self.assertEqual(op.requests[0]["headers"]["x-api-key"], "SECRET-KEY")
        self.assertEqual(op.requests[0]["url"], c.URLS["anthropic"])
        self.assertTrue(r.usage.measured)

    def test_extra_headers(self):
        op = FakeOpener(fx("openai"))
        self.ask(op, "openai", "gpt-6-luna", headers={"User-Agent": "ua"})
        self.assertEqual(op.requests[0]["headers"]["user-agent"], "ua")

    def test_unknown_model_is_refused_before_any_call(self):
        op = FakeOpener(fx("openai"))
        with self.assertRaises(c.UnknownModel):
            self.ask(op, "openai", "gpt-9")
        self.assertEqual(op.requests, [])

    def test_unpriced_model_may_be_allowed_by_a_product_that_books_flat_prices(self):
        op = FakeOpener(fx("openai"))
        r = self.ask(op, "openai", "gpt-future", require_price=False)
        self.assertEqual((len(op.requests), r.cost), (1, None))

    def test_retries_429_then_succeeds_honouring_retry_after(self):
        waits = []
        op = FakeOpener(429, fx("anthropic"), retry_after="3")
        self.ask(op, sleep=waits.append)
        self.assertEqual((len(op.requests), waits), (2, [3.0]))

    def test_retry_after_is_capped_and_retries_are_bounded(self):
        waits = []
        op = FakeOpener(503, retry_after="999")
        with self.assertRaises(c.TransientError) as cm:
            self.ask(op, retries=99, sleep=waits.append)
        self.assertEqual(len(op.requests), c.MAX_RETRIES + 1)
        self.assertEqual(set(waits), {c.MAX_RETRY_WAIT_S})
        self.assertEqual((cm.exception.code, cm.exception.status, cm.exception.maybe_billed), ("http_503", 503, False))

    def test_backoff_without_retry_after(self):
        waits = []
        with self.assertRaises(c.TransientError):
            self.ask(FakeOpener(500), retries=2, sleep=waits.append)
        self.assertEqual(waits, [1.0, 2.0])

    def test_no_retry_by_default_when_zero(self):
        op = FakeOpener(500)
        with self.assertRaises(c.TransientError):
            self.ask(op, retries=0)
        self.assertEqual(len(op.requests), 1)

    def test_4xx_is_permanent_and_not_retried(self):
        op = FakeOpener(400)
        with self.assertRaises(c.PermanentError) as cm:
            self.ask(op)
        self.assertEqual((len(op.requests), cm.exception.status, cm.exception.maybe_billed), (1, 400, False))

    def test_timeout_after_send_may_have_been_billed(self):
        with self.assertRaises(c.TransientError) as cm:
            self.ask(FakeOpener(TimeoutError("SECRET-KEY")))
        self.assertEqual((cm.exception.code, cm.exception.maybe_billed), ("network", True))

    def test_connection_refused_was_not_billed(self):
        with self.assertRaises(c.TransientError) as cm:
            self.ask(FakeOpener(urllib.error.URLError(ConnectionRefusedError())))
        self.assertFalse(cm.exception.maybe_billed)

    def test_unreadable_200_is_permanent_and_maybe_billed(self):
        for body in (b"not json", b"[1]"):
            with self.assertRaises(c.PermanentError) as cm:
                self.ask(FakeOpener(body))
            self.assertEqual((cm.exception.code, cm.exception.maybe_billed), ("unparseable", True))

    def test_errors_never_carry_key_url_or_body(self):
        for outcome in (500, 400, TimeoutError("SECRET-KEY"), RuntimeError("SECRET-KEY"), b"SECRET-KEY"):
            with self.assertRaises(c.AiError) as cm:
                self.ask(FakeOpener(outcome), retries=0)
            e = cm.exception
            self.assertNotIn("SECRET", str(e) + repr(e.args))
            self.assertIsNone(e.__cause__)
            self.assertIsNone(e.__context__)

    def test_default_opener_is_urlopen(self):
        with mock.patch("urllib.request.urlopen", return_value=FakeResp(fx("openai"))) as u:
            r = c.ask("openai", "gpt-6-luna", "q", key="K")
        self.assertEqual(u.call_args.kwargs["timeout"], 60)
        self.assertEqual(r.text[:2], "1.")


class TestPartialUsageAndCited(unittest.TestCase):
    def test_a_missing_token_count_keeps_the_other_and_stays_unmeasured(self):
        r = c.parse_response("gemini", "gemini-4-hydrogen", {"candidates": [{"content": {"parts": [{"text": "x"}]}}],
                                                             "usageMetadata": {"promptTokenCount": 40, "thoughtsTokenCount": 7}})
        self.assertEqual((r.usage.input_tokens, r.usage.output_tokens, r.usage.measured, r.cost), (40, 7, False, None))
        r = c.parse_response("gemini", "gemini-4-hydrogen", {"candidates": [{"content": {"parts": [{"text": "x"}]}}],
                                                             "usageMetadata": {"promptTokenCount": 40, "candidatesTokenCount": 3,
                                                                               "thoughtsTokenCount": 7}})
        self.assertEqual((r.usage.output_tokens, r.usage.measured), (10, True))

    def test_cited_keeps_repeats_and_sources_does_not(self):
        data = {"output": [{"type": "message", "content": [{"type": "output_text", "text": "a", "annotations": [
            {"url": "https://a.example/1"}, {"url": "https://a.example/1"}, {"url": "https://b.example/"}]}]}],
            "usage": {"input_tokens": 1, "output_tokens": 1}}
        r = c.parse_response("openai", "gpt-6.2-sol", data)
        self.assertEqual(r.cited, ["https://a.example/1", "https://a.example/1", "https://b.example/"])
        self.assertEqual(r.sources, ["https://a.example/1", "https://b.example/"])


class TestGeminiRole(unittest.TestCase):
    def test_role_is_default_and_can_be_left_out(self):
        on = c.build_request("gemini", "gemini-4-hydrogen", "q", key="K")
        off = c.build_request("gemini", "gemini-4-hydrogen", "q", key="K", gemini_role=False)
        self.assertEqual(on.body["contents"], [{"role": "user", "parts": [{"text": "q"}]}])
        self.assertEqual(off.body["contents"], [{"parts": [{"text": "q"}]}])


class TestPriceAndKind(unittest.TestCase):
    def test_price_is_the_one_formula(self):
        r = {"in": 1.50, "out": 7.50, "search": 14.00}
        self.assertEqual(c.price(r, 230, 2392, 2), round(230 * 1.5 / 1e6 + 2392 * 7.5 / 1e6 + 2 * 14 / 1000, 6))
        self.assertEqual(c.price({"in": 2.0, "out": 10.0, "search": 10.0}, 1_000_000, 1_000_000, 1000), 22.0)

    def test_network_error_names_only_the_exception_class(self):
        with self.assertRaises(c.TransientError) as cm:
            c.send("openai", c.Request("https://x.example/", {}, {}), opener=FakeOpener(TimeoutError("secret text")), retries=0)
        self.assertEqual(cm.exception.kind, "TimeoutError")
        self.assertNotIn("secret", str(cm.exception) + cm.exception.kind)


if __name__ == "__main__":
    unittest.main()
