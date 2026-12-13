"""The request bodies and headers the three engines and the extractor send, built by the shared aicore client."""
import asyncio
import json

import httpx

from helpers import CANARIES, anthropic_payload, gemini_payload, openai_payload
from src import providers


def sent(engine, reply, location="Austin, US"):
    seen = []

    def handler(req):
        seen.append((str(req.url), dict(req.headers), json.loads(req.content)))
        return httpx.Response(200, json=reply)

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
            return await providers.Providers(c, asyncio.sleep).ask(engine, "best crm?", location)
    ans = asyncio.run(go())
    return seen[0], ans


def test_chatgpt_request():
    (url, headers, body), ans = sent("chatgpt", openai_payload("1. **Asana**", ["https://asana.com"]))
    assert url == "https://api.openai.com/v1/responses"
    assert headers["authorization"] == "Bearer " + CANARIES["OPENAI_API_KEY"]
    assert body == {"model": "gpt-6-luna", "input": "best crm?", "max_tool_calls": 1,
                    "tools": [{"type": "web_search", "user_location": {"type": "approximate", "city": "Austin", "country": "US"}}]}
    assert (ans.urls, ans.search_used) == (["https://asana.com"], True)


def test_claude_request_uses_the_one_anthropic_version():
    (url, headers, body), ans = sent("claude", anthropic_payload("1. **Asana**"), location="")
    assert url == "https://api.anthropic.com/v1/messages"
    assert headers["anthropic-version"] == "2023-06-01" and headers["x-api-key"] == CANARIES["ANTHROPIC_API_KEY"]
    assert body["max_tokens"] == providers.MAX_ANSWER_TOKENS
    assert body["tools"] == [{"type": "web_search_20250305", "name": "web_search", "max_uses": 1}]
    assert ans.search_used


def test_gemini_request_and_host_title_urls():
    (url, headers, body), ans = sent("gemini", gemini_payload("1. **Asana**", ["https://v.example/r"]))
    assert url.endswith("models/gemini-3.5-flash-lite:generateContent")
    assert headers["x-goog-api-key"] == CANARIES["GEMINI_API_KEY"]
    assert body == {"contents": [{"role": "user", "parts": [{"text": "best crm?"}]}], "tools": [{"google_search": {}}]}
    assert ans.search_used
