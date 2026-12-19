"""CR-apify-free-sample-and-surface-fixes-2026-12-17: a free-plan run is a 1-question sample on 1 engine, uncharged."""
import json
import os
import pathlib
from decimal import Decimal

import pytest

from helpers import ROOT, drive, inp, runner
from src import config


@pytest.fixture
def free(monkeypatch):
    monkeypatch.delenv("APIFY_USER_IS_PAYING", raising=False)


@pytest.mark.usefixtures("free")
def test_free_plan_sample_asks_one_question_on_one_engine_uncharged():
    res = drive(inp(promptCount=3, engines=["gemini", "claude"]), pricing=runner.Pricing(result_usd=Decimal("0.05")))
    assert res.ok is True
    assert res.fake.calls == ["chatgpt", "extractor"]  # exactly 1 answer call, on chatgpt, whatever was chosen
    assert res.charged == [] and len(res.uncharged) == 1
    (row,) = res.rows
    assert row["status"] == "ok" and row["engine"] == "chatgpt" and row["promptIndex"] == 1 and row["errorCode"] is None
    assert row["answerText"] and row["citedUrls"] is not None and row["competitors"] is not None and row["mentioned"] is True
    assert res.summary["reason"] == "free_plan_sample" and config.FREE_SAMPLE_MESSAGE in res.summary["warnings"]
    assert "Free-plan sample" in res.msg and "Upgrade to a paid Apify plan" in res.msg and "not by Apify" in res.msg
    assert res.statuses == ["Free-plan sample: asking 1 engine 1 question (not charged)."]


@pytest.mark.usefixtures("free")
def test_free_plan_sample_uses_the_first_custom_question():
    res = drive(inp(prompts=["Which task tool do teams like most?", "Second question here"]))
    assert [r["prompt"] for r in res.rows] == ["Which task tool do teams like most?"] and res.fake.count("chatgpt") == 1


@pytest.mark.usefixtures("free")
def test_free_plan_sample_skips_the_max_charge_check():
    # nothing is charged, so a low maximum charge does not stop the sample
    res = drive(inp(promptCount=3), pricing=runner.Pricing(result_usd=Decimal("1"), max_total_usd=Decimal("0.01")))
    assert res.ok and res.charged == [] and res.fake.count("chatgpt") == 1


@pytest.mark.usefixtures("free")
@pytest.mark.parametrize("value", ["0", "false", "FALSE", "off", "Off", " Off ", " 0 "])
def test_kill_switch_returns_the_note_row_and_zero_calls(monkeypatch, value):
    monkeypatch.setenv("FREE_SAMPLE_ENABLED", value)
    res = drive(inp(promptCount=3))
    assert res.ok is True and res.fake.calls == [] and res.charged == []
    (row,) = res.uncharged
    assert row["status"] == "skipped" and row["errorCode"] == "paid_plan_required" and res.summary["reason"] == "paid_plan_required"


@pytest.mark.usefixtures("free")
@pytest.mark.parametrize("value", [None, "", "1", "true", "on", "yes"])
def test_kill_switch_unset_or_on_gives_the_sample(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("FREE_SAMPLE_ENABLED", raising=False)
    else:
        monkeypatch.setenv("FREE_SAMPLE_ENABLED", value)
    res = drive(inp(promptCount=1))
    assert res.summary["reason"] == "free_plan_sample" and res.fake.count("chatgpt") == 1


def test_sample_spend_cap_is_small_and_covers_one_answer_and_one_extraction():
    one = config.COST_ESTIMATE[config.FREE_SAMPLE_ENGINE] + config.COST_ESTIMATE["extractor"]
    assert one <= config.FREE_SAMPLE_MAX_PROVIDER_COST < 2 * one and config.FREE_SAMPLE_MAX_PROVIDER_COST < config.DEFAULT_MAX_PROVIDER_COST
    assert config.free_sample_max_provider_cost() == Decimal("0.03")


@pytest.mark.usefixtures("free")
def test_sample_over_its_spend_cap_gets_budget_cap_and_no_call(monkeypatch):
    monkeypatch.setitem(config.COST_ESTIMATE, "chatgpt", Decimal("0.05"))  # a provider that would cost more than the cap
    res = drive(inp(promptCount=3))
    assert res.fake.calls == [] and [r["errorCode"] for r in res.rows] == ["budget_cap"] and res.charged == []
    assert res.ok is True and res.summary["reason"] == "free_plan_sample" and "no answer came back" in res.msg


@pytest.mark.usefixtures("free")
def test_sample_cap_never_exceeds_a_lower_run_cap(monkeypatch):
    monkeypatch.setenv("MAX_PROVIDER_COST_PER_RUN_USD", "0.01")
    res = drive(inp(promptCount=1))
    assert res.fake.calls == [] and res.rows[0]["errorCode"] == "budget_cap"


@pytest.mark.usefixtures("free")
def test_sample_with_chatgpt_switched_off_is_one_uncharged_error_row(monkeypatch):
    monkeypatch.setenv("DISABLED_ENGINES", "chatgpt")
    res = drive(inp(promptCount=2))
    assert res.fake.calls == [] and [r["errorCode"] for r in res.rows] == ["engine_not_configured"] and res.charged == []


def test_paying_run_is_unchanged(monkeypatch):
    monkeypatch.setenv("APIFY_USER_IS_PAYING", "1")
    res = drive(inp(promptCount=3))
    assert len(res.rows) == len(res.charged) == 9 and res.summary.get("reason") != "free_plan_sample" and "sample" not in res.msg


def test_fake_mode_keeps_six_rows_for_the_qa_sandbox(monkeypatch):
    # qa/env/actors.env: USE_FAKE_PROVIDERS=1, FREE_PLAN_MAX_ROWS=6, not paying. The sample never starts there (cap 6, not 0).
    monkeypatch.delenv("APIFY_USER_IS_PAYING", raising=False)
    monkeypatch.setenv("USE_FAKE_PROVIDERS", "1")
    assert config.max_rows() == 6
    monkeypatch.setenv("FREE_PLAN_MAX_ROWS", "6")
    assert config.max_rows() == 6
    monkeypatch.delenv("USE_FAKE_PROVIDERS")
    res = drive(inp(promptCount=3))
    assert len(res.rows) == 6 and res.summary.get("reason") != "free_plan_sample"


def test_qa_env_file_still_sets_six_rows():
    repo = pathlib.Path(os.environ.get("REPO_ROOT") or ROOT.parents[1])  # the staged copy runs from a temporary overlay
    assert "FREE_PLAN_MAX_ROWS=6" in (repo / "qa" / "env" / "actors.env").read_text()

def test_texts_name_no_provider_and_state_the_free_plan_limit():
    schema = json.loads((ROOT / ".actor" / "input_schema.json").read_text())
    top = schema["description"]
    assert top.startswith("Free Apify plan") and "1 question" in top and "not by Apify" in top
    assert schema["properties"]["engines"]["title"] == "Engines"  # pass 2: the caveat moved into the field description
    assert "Free Apify plan: 1 answer only" in schema["properties"]["engines"]["description"]
    readme = (ROOT / "README.md").read_text()
    assert "Free Apify plan: 1 answer only (1 question, 1 engine), not charged." in readme.split("\n\n")[1]
    assert "not by Apify" in readme and "Paid Apify plan only" not in readme

