"""Local fake providers: USE_FAKE_PROVIDERS=1 works offline and is refused on the platform."""
import asyncio

import httpx
import pytest

from helpers import inp
from src import config, providers, runner


def test_fake_switch_refused_at_home(monkeypatch):
    monkeypatch.setenv("USE_FAKE_PROVIDERS", "1")
    monkeypatch.setenv("APIFY_IS_AT_HOME", "1")
    with pytest.raises(config.ConfigError):
        config.use_fake_providers()
    monkeypatch.delenv("APIFY_IS_AT_HOME")
    assert config.use_fake_providers() is True
    monkeypatch.setenv("USE_FAKE_PROVIDERS", "0")
    assert config.use_fake_providers() is False


def test_prefill_input_with_fake_providers_gives_valid_rows_and_summary(monkeypatch):
    monkeypatch.setenv("USE_FAKE_PROVIDERS", "1")
    for k in ("OPENAI_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(k)
    pushed, box = [], {}

    async def push(row, charge):
        pushed.append((row, charge))
        return False

    async def noop(_):
        return None

    async def summ(s):
        box["s"] = s

    async def go():
        async with httpx.AsyncClient(transport=providers.fake_transport()) as c:
            return await runner.run(inp(engines=["chatgpt", "gemini", "claude"], includeAnswerText=True), client=c, push=push,
                                    set_status=noop, set_summary=summ)
    ok, msg = asyncio.run(go())
    assert ok and len(pushed) == 9 and all(c and r["status"] == "ok" and r["mentioned"] and r["rank"] == 1 for r, c in pushed)
    for r, _ in pushed:  # the output fields are non-empty (the weekly QA check of CR-apify-brand-mention-output-and-listing)
        if r["engine"] == "gemini":       # Google-grounded: no answer text, citations or competitor names in the dataset
            assert r["answerText"] is None and r["citedUrls"] is None and r["competitors"] is None and r["competitorCount"] == 2
        else:
            assert r["competitors"] == ["Trello", "Monday.com"]
            assert r["answerText"].startswith("Here are some options") and r["citedUrls"] == ["https://asana.com/pricing"]
    assert box["s"]["overall"]["mentionRate"] == 1.0 and box["s"]["engines"]["gemini"]["rowsOk"] == 3


def test_fake_mode_free_plan_keeps_six_rows(monkeypatch):
    """Offline fake mode (local runs) is unchanged by the free-plan zero-burn rule: 6 rows, no network."""
    monkeypatch.setenv("USE_FAKE_PROVIDERS", "1")
    monkeypatch.delenv("APIFY_USER_IS_PAYING")
    assert config.free_plan_max_rows() == 6 and config.max_rows() == 6
    monkeypatch.delenv("USE_FAKE_PROVIDERS")
    assert config.free_plan_max_rows() == 0 and config.max_rows() == 0
    monkeypatch.setenv("APIFY_USER_IS_PAYING", "1")
    assert config.max_rows() == config.PAID_MAX_ROWS
