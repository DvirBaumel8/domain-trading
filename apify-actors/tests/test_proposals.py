"""Proposal format checker. Offline."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("apify_compat", ROOT / "tools" / "apify_compat.py")
compat = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compat)
A = "broken-link-auditor"
GOOD = {"title": "Broken Link Checker", "description": "Find dead links on a site.", "seoTitle": "t", "seoDescription": "d",
        "categories": ["SEO_TOOLS"], "why": "Store search shows 3 users in 30 days", "source_urls": ["https://apify.com/x"],
        "price_note": "Dvir decides prices"}


@pytest.fixture
def prop(tmp_path, monkeypatch):
    monkeypatch.setattr(compat, "PROPOSALS", tmp_path)
    def write(data=None, readme=None, name=A):
        if data is not None:
            (tmp_path / f"{name}.json").write_text(json.dumps(data))
        if readme is not None:
            (tmp_path / f"{name}.README.md").write_text(readme)
        return compat.check_proposals([name])
    return write


def test_repo_proposals_pass():
    assert compat.check_proposals() == []


def test_empty_passes(prop):
    assert compat.check_proposals() == []


def test_valid_passes_with_price_note(prop):
    assert prop(GOOD) == []


@pytest.mark.parametrize("key", ["pricingInfos", "pricePerEvent", "monetization", "foo"])
def test_bad_keys_rejected(prop, key):
    assert prop({**GOOD, key: 1})


def test_description_limit(prop):
    n = compat._max_description()
    assert prop({**GOOD, "description": "a" * n}) == []
    assert prop({**GOOD, "description": "a" * (n + 1)})


def test_unknown_actor(prop):
    assert prop(GOOD, name="nope")


def test_unknown_backticked_input(prop):
    assert prop({**GOOD, "description": "Use `noSuchInput` now"})
    assert prop(GOOD, readme="# Input\nSet `noSuchInput`\n")


def test_known_backticked_input_ok(prop):
    k = next(iter(json.loads((ROOT / A / ".actor" / "input_schema.json").read_text())["properties"]))
    assert prop({**GOOD, "description": f"Set `{k}` to start"}) == []


@pytest.mark.parametrize("word", ["guaranteed", "#1", "best", "unlimited", "100%", "official", "12 users", "40 runs"])
def test_claim_words_rejected(prop, word):
    assert prop({**GOOD, "description": f"This is {word} tool"})


def test_realtime_only_if_readme_has_it(prop):
    has = "real-time" in (ROOT / A / "README.md").read_text().lower()
    assert bool(prop({**GOOD, "description": "A real-time tool"})) != has


def test_readme_must_keep_headings(prop):
    cur = (ROOT / A / "README.md").read_text().lower()
    full = "".join(f"# {h}\n" for h in ("Input", "Output", "Pricing"))
    assert prop(None, readme=full) == []
    for h in ("Input", "Output", "Pricing"):
        if f"# {h.lower()}" in cur:
            assert any(h in e for e in prop(None, readme=full.replace(f"# {h}\n", "")))
