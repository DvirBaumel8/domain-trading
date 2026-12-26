"""A29: listing rules for this Actor (the repo-wide tests/test_listing.py runs the same rules; these name the Actor's own)."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACTOR = json.loads((ROOT / ".actor" / "actor.json").read_text())
README = (ROOT / "README.md").read_text()


def test_a29_title_and_text_limits():
    assert ACTOR["title"] == "AI Search Visibility Checker: Brand Mentions in AI Answers"
    assert ACTOR["name"] == "ai-brand-mention-check" and ACTOR["version"] == "0.2"  # S6: the Apify version that builds 0.2.x (0.3 was a repo label only)


def test_a29_no_off_apify_links_in_readme():
    # Outside fenced examples only: the output example shows a cited URL as data, which is not a link on the page.
    assert not re.search(r"https?://(?!(?:apify|console\.apify)\.com)", re.sub(r"```.*?```", "", README, flags=re.S))


def test_a29_memory_and_run_options():
    assert ACTOR["minMemoryMbytes"] == 256 and ACTOR["defaultRunOptions"] == {"memoryMbytes": 256, "timeoutSecs": 600}


def test_input_schema_shape():
    schema = json.loads((ROOT / ".actor" / "input_schema.json").read_text())
    assert schema["required"] == ["brand"] and schema["properties"]["engines"]["items"]["enum"] == ["chatgpt", "gemini", "claude"]
    assert {k: v["prefill"] for k, v in schema["properties"].items() if "prefill" in v} == {
        "brand": "Acme Tasks", "domain": "example.com", "category": "project management software", "promptCount": 3,
        "engines": ["chatgpt", "gemini", "claude"], "includeAnswerText": True}


def test_dataset_schema_lists_every_row_field():
    from helpers import drive, inp
    row = drive(inp(promptCount=1, engines=["claude"])).rows[0]
    ds = json.loads((ROOT / ".actor" / "dataset_schema.json").read_text())["fields"]
    assert set(row) == set(ds["properties"]) and set(ds["required"]) == {"brand", "engine", "prompt", "status", "checkedAt"}


def test_no_prices_and_self_contained_and_only_two_dependencies():
    for p in (ROOT / "src").glob("*.py"):
        text = p.read_text()
        assert not re.search(r"ai-visibility-check|ai_visibility|from aivis|import aivis", text), p
    reqs = (ROOT / "requirements.txt").read_text().split()
    assert reqs == ["apify>=4.3.0,<5", "httpx>=0.27"]
    assert "pillow" not in (ROOT / "requirements.txt").read_text().lower()


PROVIDER_NAMES = re.compile(r"(?i)chatgpt|openai|gemini|google|claude|anthropic")


def _strings(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for k, v in node.items():
            if k not in ("enum", "default", "prefill"):  # engine ids are bare input values
                yield from _strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v)


def _marketing(readme: str) -> str:
    """The README without fenced JSON examples, and without a technical Providers section (one factual line, when present)."""
    text = re.sub(r"```.*?```", "", readme, flags=re.S)
    parts = re.split(r"(?m)^(?=## )", text)
    kept = []
    for part in parts:
        if part.startswith("## Providers"):
            assert len([ln for ln in part.splitlines()[1:] if ln.strip()]) == 1, "Providers section must be one factual line"
            continue
        kept.append(part)
    return "".join(kept)


def test_no_provider_or_product_names_in_listing_copy():
    for key in ("title", "seoTitle", "description", "seoDescription"):
        assert not PROVIDER_NAMES.search(ACTOR[key]), key
    assert not PROVIDER_NAMES.search(_marketing(README))
    for name in ("input_schema.json", "dataset_schema.json", "output_schema.json"):
        for text in _strings(json.loads((ROOT / ".actor" / name).read_text())):
            assert not PROVIDER_NAMES.search(text), (name, text)


def test_name_guard_catches_a_provider_name():
    assert PROVIDER_NAMES.search("Asks ChatGPT") and PROVIDER_NAMES.search("by Google") and not PROVIDER_NAMES.search("AI assistants")


def test_readme_names_the_answer_fields_and_shows_a_valid_output_row():
    returns = re.search(r"\*\*Returns\*\*(.*)", README).group(1)
    assert {"answerText", "citedUrls", "competitors"} <= set(re.findall(r"`(\w+)`", returns))
    assert "ignored" not in README and "includeAnswerText" in README and "1,500" in README
    example = json.loads(re.search(r"## What a row looks like.*?```json\n(.*?)\n```", README, re.S).group(1))
    ds = json.loads((ROOT / ".actor" / "dataset_schema.json").read_text())["fields"]["properties"]
    assert set(example) == set(ds)


def _matches(value, types):
    types = types if isinstance(types, list) else [types]
    return any({"null": value is None, "string": isinstance(value, str), "boolean": isinstance(value, bool),
                "integer": isinstance(value, int) and not isinstance(value, bool), "array": isinstance(value, list)}[t] for t in types)


def test_rows_validate_against_the_dataset_schema(monkeypatch):
    """CR-apify-brand-mention-output-and-listing: ok and error rows fit the declared types, list items included."""
    import httpx
    from helpers import Fake, drive, inp
    fake = Fake()
    fake.urls = {"chatgpt": ["https://asana.com/pricing"]}
    fake.behave["gemini"] = lambda n, req: httpx.Response(500, text="down")
    res = drive(inp(promptCount=1), fake)
    ds = json.loads((ROOT / ".actor" / "dataset_schema.json").read_text())["fields"]["properties"]
    assert {r["status"] for r in res.rows} == {"ok", "error"}
    monkeypatch.delenv("APIFY_USER_IS_PAYING")
    monkeypatch.setenv("FREE_SAMPLE_ENABLED", "1")
    note = drive(inp(promptCount=1)).rows  # the owner-switched sample row fits the schema too
    assert [r["status"] for r in note] == ["ok"]
    monkeypatch.setenv("FREE_SAMPLE_ENABLED", "0")
    note += drive(inp(promptCount=1)).rows  # and so does the note row when the sample is switched off
    assert [r["status"] for r in note] == ["ok", "skipped"]
    for row in res.rows + note:
        assert set(row) == set(ds)
        for k, v in row.items():
            assert _matches(v, ds[k]["type"]), (k, v)
            if isinstance(v, list):
                assert all(_matches(x, ds[k]["items"]["type"]) for x in v), k


def test_rows_export_answer_text_urls_and_competitors_and_the_summary_stays_derived():
    from helpers import Fake, drive, inp
    text = "1. **Asana** - views\n2. **Trello** - boards\n"
    fake = Fake(lambda e, p: text)
    fake.urls = {"gemini": ["https://asana.com/x"], "chatgpt": ["https://example.org/y", "https://example.org/y"], "claude": ["https://example.net/z"]}
    res = drive(inp(promptCount=1), fake)
    by = {r["engine"]: r for r in res.rows}
    assert by["chatgpt"]["competitors"] == by["claude"]["competitors"] == ["Trello"]
    assert by["chatgpt"]["answerText"] == by["claude"]["answerText"] == text.rstrip()
    assert by["chatgpt"]["citedUrls"] == ["https://example.org/y"] and by["claude"]["citedUrls"] == ["https://example.net/z"]
    # Google-grounded rows: derived fields only, never the answer text or its citations
    assert by["gemini"]["answerText"] is None and by["gemini"]["citedUrls"] is None and by["gemini"]["brandCited"] is True
    assert by["gemini"]["competitors"] is None and by["gemini"]["competitorCount"] == 1
    assert not any(w in json.dumps(res.summary) for w in ("Trello", "boards", "https://"))  # the summary keeps rates only


def test_answer_text_is_trimmed_to_1500_characters():
    from helpers import Fake, drive, inp
    long = "1. **Trello** - boards\n" + "word " * 1000
    row = drive(inp(promptCount=1, engines=["claude"]), Fake(lambda e, p: long)).rows[0]
    assert len(row["answerText"]) <= 1500 and long.startswith(row["answerText"]) and len(row["answerText"]) >= 1495


def test_include_answer_text_false_leaves_only_the_text_out():
    from helpers import Fake, drive, inp
    fake = Fake()
    fake.urls = {"claude": ["https://asana.com/pricing"]}
    row = drive(inp(promptCount=1, engines=["claude"], includeAnswerText=False), fake).rows[0]
    assert row["answerText"] is None and row["citedUrls"] == ["https://asana.com/pricing"] and row["competitors"] == ["Trello", "Monday.com"]


def test_error_rows_carry_no_answer_urls_or_names():
    import httpx
    from helpers import Fake, drive, inp
    fake = Fake()
    fake.behave["claude"] = lambda n, req: httpx.Response(500, text="Trello secret body")
    row = drive(inp(promptCount=1, engines=["claude"]), fake).rows[0]
    assert row["status"] == "error" and row["answerText"] is None and row["citedUrls"] is None and row["competitors"] is None


def test_gemini_rows_have_no_competitor_names_but_keep_the_count():
    from helpers import Fake, drive, inp
    rows = drive(inp(promptCount=2, engines=["gemini"]), Fake(lambda e, p: "1. **Trello** - boards\n2. **Jira** - issues\n")).rows
    assert rows and all(r["status"] == "ok" for r in rows)
    assert all(r["competitors"] is None and r["competitorCount"] == 2 for r in rows)
    assert all(r["answerText"] is None and r["citedUrls"] is None for r in rows)


def test_pass2_no_self_undercut_and_free_plan_line():
    """CR-pass2-customer-eye P1-Apify: no "small, low-cost models"; the short description states paid plans only."""
    for rel in ("README.md", ".actor/input_schema.json", "src/summary.py"):
        assert "low-cost" not in (ROOT / rel).read_text(), rel
    assert "Paid Apify plans only." in ACTOR["description"]
    assert len(ACTOR["description"]) <= 300
