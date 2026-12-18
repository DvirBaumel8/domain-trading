"""CR-apify-trust-clarity-copy-pack-2026-12-18 (offline, $0): the staged copies under proposals/trust-copy-2026-12-18/.

Full copies of 5 live actor folders, with Store text changes only. Checks the staged content (the live tree hashes are in
the QA report, docs/qa/2026-12-18-apify-trust-copy.md, since a test cannot pin them across a later move):
1. no proposals path can select a live actor for a rebuild, and the stage is not an actor folder;
2. ai-brand-mention-check: "Free Apify plan: 1-question sample" in the description (at most 300 characters) and near the top
   of the README, with the number from the code;
3. bulk-pagespeed-checker: no "every page in your sitemap" in title, description or README; the title says a list of URLs;
4. each README has a sample output table before the **Returns** line, with dataset field names as columns and values that
   match a stored row (the README's own JSON examples or proposals/cold-start-2026-12-16/<actor>/sample-output.json);
5. the repo listing rules, the real-domain and free-plan disclosure lints and the claim-word rule hold on the staged copies,
   and each staged suite's customer-text tests pass in a temporary copy.
The stage folder may be removed after the move: every test here then skips.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import test_listing
import test_surface_fixes as sf
from test_cold_start_pack import real_domains

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "proposals" / "trust-copy-2026-12-18"
COLD = ROOT / "proposals" / "cold-start-2026-12-16"
ACTORS5 = ["ai-brand-mention-check", "bulk-domain-availability-checker", "bulk-pagespeed-checker", "domain-checkup-report",
           "podcast-transcriber"]
sys.path.insert(0, str(ROOT / "tools"))
import apify_changed as changed  # noqa: E402
import apify_compat as compat  # noqa: E402

# CR-apify-risk-followups-and-icon-2026-12-18: the one file added to a copy (bulk-pagespeed-checker had no icon)
NEW_FILES = {("bulk-pagespeed-checker", "logo.png")}

pytestmark = pytest.mark.skipif(not STAGE.exists(), reason="stage folder removed after the move")


def staged_files():
    return sorted(p for p in STAGE.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def text(actor, rel="README.md"):
    return (STAGE / actor / rel).read_text(encoding="utf-8")


def actor_json(actor, where=STAGE):
    return json.loads((where / actor / ".actor" / "actor.json").read_text())


def first_screen(actor):
    return text(actor).split("\n## ", 1)[0]


# ---- 1. where the copies are
def test_stage_holds_the_five_actors_and_no_new_file():
    assert sorted(p.name for p in STAGE.iterdir()) == ACTORS5
    for p in staged_files():
        actor, rel = p.relative_to(STAGE).parts[0], Path(*p.relative_to(STAGE).parts[1:])
        if (actor, str(rel)) in NEW_FILES:
            continue
        assert (ROOT / actor / rel).exists(), p  # a full copy of the live folder, no file added


def test_no_proposals_path_selects_a_live_actor_and_the_stage_is_not_an_actor():
    rels = [str(p.relative_to(ROOT.parent)) for p in staged_files()]
    assert rels and all(r.startswith("apify-actors/proposals/trust-copy-2026-12-18/") for r in rels)
    assert changed.select(rels) == []
    assert "proposals" not in {p.parent.parent.name for p in ROOT.glob("*/.actor/actor.json")}
    assert compat.check_proposals() == []


# ---- 2. ai-brand-mention-check free-plan sample line
def max_description():
    spec = importlib.util.spec_from_file_location("sync_store_meta", ROOT / "tools" / "sync-store-meta.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.MAX_DESCRIPTION


def test_brand_mention_free_sample_line_in_description_and_readme_top():
    a = "ai-brand-mention-check"
    desc = actor_json(a)["description"]
    assert "Free Apify plan: 1-question sample" in desc and len(desc) <= max_description() == 300
    assert "Free Apify plan: 1-question sample" in text(a).split("\n\n")[1]  # the first paragraph under the title
    assert re.search(r"(?m)^FREE_SAMPLE_QUESTIONS\s*=\s*1$", text(a, "src/config.py"))  # the number is the code's


# ---- 3. bulk-pagespeed-checker title
def test_pagespeed_title_says_a_list_of_urls_and_no_sitemap_promise():
    a = "bulk-pagespeed-checker"
    j = actor_json(a)
    for t in (j["title"], j["description"], j["seoTitle"], j["seoDescription"], text(a)):
        assert not re.search(r"(?i)every page in your sitemap", t)
    assert "list of urls" in j["title"].lower() and "list of urls" in j["description"].lower()
    assert text(a).splitlines()[0] == f"# {j['title']}"
    assert "Sitemap URL Extractor" in text(a) and "does not read sitemaps itself" in text(a)  # the pointer section stays


def test_domain_checkup_keeps_the_not_charged_sentence_and_its_pinned_hash():
    import hashlib
    a = "domain-checkup-report"
    assert "Lines that are not a domain are never charged." in text(a)
    snap = json.loads(text(a, "tests/live_listing_snapshot.json"))
    assert snap["readme_sha256"] == hashlib.sha256((STAGE / a / "README.md").read_bytes()).hexdigest()
    assert {k: snap[k] for k in ("title", "description", "seoTitle", "seoDescription")} == {
        k: actor_json(a)[k] for k in ("title", "description", "seoTitle", "seoDescription")}


# ---- 4. sample output table
def sample_table(actor):
    """(columns, rows) of the first Markdown table on the first screen; it must come before the **Returns** line."""
    first = first_screen(actor)
    lines = first.splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith("| "))
    assert start < next(i for i, ln in enumerate(lines) if ln.startswith("**Returns**"))
    block = []
    for ln in lines[start:]:
        if not ln.startswith("|"):
            break
        block.append([c.strip() for c in ln.strip().strip("|").split("|")])
    assert re.fullmatch(r"-+", block[1][0])
    return [c.strip("`") for c in block[0]], block[2:]


def stored_rows(actor):
    """Rows kept in the repo: every JSON object example in the staged README, and the cold-start sample output."""
    rows = []
    for b in re.findall(r"```json\n(.*?)\n```", text(actor), re.S):
        try:
            v = json.loads(b)
        except ValueError:
            continue
        rows += [v] if isinstance(v, dict) else []
    if (COLD / actor / "sample-output.json").exists():
        rows += json.loads((COLD / actor / "sample-output.json").read_text())["rows"]
    return rows


def cell(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, list):
        return ", ".join(cell(x) for x in v)
    return str(v)


def pick(row, dotted):
    """The value at a dotted field path; a field an abridged example leaves out reads as an empty cell."""
    for part in dotted.split("."):
        if not isinstance(row, dict) or part not in row:
            return None
        row = row[part]
    return row


def matches(stored, cols, cells):
    return all(cell(pick(stored, c)) == v for c, v in zip(cols, cells))


@pytest.mark.parametrize("actor", ACTORS5)
def test_readme_shows_a_sample_table_of_stored_rows_before_the_field_list(actor):
    cols, rows = sample_table(actor)
    props = json.loads(text(actor, ".actor/dataset_schema.json"))["fields"]["properties"]
    assert len(cols) >= 5 and all(c.split(".")[0] in props for c in cols), cols
    assert rows and all(len(r) == len(cols) for r in rows)
    stored = stored_rows(actor)
    for r in rows:
        assert any(matches(s, cols, r) for s in stored), r
        assert any(r[0] == cell(pick(s, cols[0])) for s in stored if cols[0] in s), r  # the key column is never left out
    assert re.search(r"(?i)illustrative|real run", first_screen(actor).split("\n| ")[0])  # the label says what the rows are


def test_table_reader_rejects_a_made_up_value():
    cols, rows = sample_table("domain-checkup-report")
    s = stored_rows("domain-checkup-report")
    bad = [v if c != "score" else "99" for c, v in zip(cols, rows[0])]
    assert any(matches(x, cols, rows[0]) for x in s) and not any(matches(x, cols, bad) for x in s)


# ---- 5. listing rules, lints and claim words on the staged copies
@pytest.mark.parametrize("actor", ACTORS5)
def test_repo_listing_rules_hold_on_the_staged_copy(actor, monkeypatch):
    monkeypatch.setattr(test_listing, "ROOT", STAGE)
    test_listing.test_seo_limits_and_titles(actor)
    test_listing.test_readme_title_matches_and_first_screen(actor)
    test_listing.test_returns_line_names_real_dataset_fields(actor)
    test_listing.test_readme_ends_with_permissions(actor)
    test_listing.test_no_dollar_amounts_or_unsupported_claims(actor)
    assert 1 <= len(actor_json(actor)["description"]) <= 300


# podcast-transcriber's free-plan disclosure fix is staged in proposals/surface-fixes-2026-12-17/ and not moved yet; this
# copy starts from the live folder, so the two packs are merged at the move. Named here so the gap is never silent.
DISCLOSURE_PENDING = {"podcast-transcriber"}


@pytest.mark.parametrize("actor", ACTORS5)
def test_real_domain_and_free_plan_lints_pass_on_the_staged_copy(actor):
    for rel in sf.SURFACE:
        p = STAGE / actor / rel
        if p.exists():
            body = p.read_text(encoding="utf-8")
            assert [d for d in real_domains(body) if d not in sf.ALLOWED_REAL and sf.PLACEHOLDER not in d] == [], (actor, rel)
            assert not sf.BARE_KEYWORDS.search(body), (actor, rel)
    src = "\n".join(p.read_text() for p in (STAGE / actor / "src").glob("*.py"))
    if sf.FREE_SIGNAL.search(src):
        n, word = next((int(m.group(1)), w) for c, w in sf.CAP_CONSTANTS if (m := re.search(rf"(?m)^{c}\s*=\s*(\d+)", src)))
        top = json.loads(text(actor, ".actor/input_schema.json")).get("description", "")
        ok = sf.states(top, n, word) and "not by" in top and sf.states(text(actor), n, word)
        if not ok and actor in DISCLOSURE_PENDING and (sf.STAGE / actor / ".actor" / "input_schema.json").exists():
            assert sf.disclosure_problems("staged", [actor]) == []  # the fix waits, ready, in the other pack
            return
        assert ok, actor


@pytest.mark.parametrize("actor", ACTORS5)
def test_no_new_claim_words(actor):
    # proposals/README.md: no new claim word or user/run count in the changed text (words the live text already has stay)
    hits = lambda t: set(compat._claim_hits(t, allow_realtime=False))  # noqa: E731
    live, staged = actor_json(actor, ROOT), actor_json(actor)
    for k in ("title", "description", "seoTitle", "seoDescription"):
        assert hits(staged[k]) <= hits(live[k]), (actor, k)
    assert hits(text(actor)) <= hits((ROOT / actor / "README.md").read_text(encoding="utf-8")), actor


@pytest.mark.parametrize("actor", ACTORS5)
def test_staged_customer_text_tests_pass_in_a_temporary_copy(actor, tmp_path):
    work = tmp_path / actor
    shutil.copytree(STAGE / actor, work, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    # The test files that read the customer files (code is unchanged; the full suite of each copy runs in the QA report).
    targets = sorted(str(f.relative_to(work)) for f in (work / "tests").glob("test_*.py")
                     if re.search(r"README|input_schema|dataset_schema|actor\.json|live_listing_snapshot", f.read_text()))
    assert targets, f"{actor}: no test reads its customer files"
    env = dict(os.environ, REPO_ROOT=str(ROOT.parent), PYTHONDONTWRITEBYTECODE="1")
    res = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *targets], cwd=work, env=env,
                         capture_output=True, text=True, timeout=900)
    assert res.returncode == 0, res.stdout[-3000:] + res.stderr[-2000:]


# ---- CR-apify-risk-followups-and-icon-2026-12-18
def test_brand_mention_engines_wording_matches_the_readme_and_names_no_provider():
    a = "ai-brand-mention-check"
    i = json.loads(text(a, ".actor/input_schema.json"))
    title, desc = i["properties"]["engines"]["title"], i["description"]
    for t in (title, desc):
        assert "first engine of the Engines list" not in t and "first engine only" not in t
        assert not re.search(r"(?i)chat ?gpt|openai|gemini|google|claude|anthropic", t)
    assert "one fixed engine" in title and "the first in the default" in title
    assert "one fixed engine only (the first in the default Engines list, whatever you chose)" in desc
    assert "(the first in the default Engines list, whatever you chose)" in text(a)  # the README's own words
    assert i["properties"]["engines"]["items"]["enum"] == ["chatgpt", "gemini", "claude"]  # engine ids stay


def test_podcast_merges_the_surface_fixes_copy():
    a, sf_copy = "podcast-transcriber", ROOT / "proposals" / "surface-fixes-2026-12-17" / "podcast-transcriber"
    assert text(a, ".actor/input_schema.json") == (sf_copy / ".actor" / "input_schema.json").read_text(encoding="utf-8")
    i = json.loads(text(a, ".actor/input_schema.json"))
    assert "confirmRights" in i["required"] and "prefill" not in i["properties"]["confirmRights"]
    assert i["properties"]["confirmRights"].get("default") is not True
    r = text(a)
    assert "**15 audio minutes**" in r and "| episodeTitle |" in first_screen(a)
    assert "Deploying from the repo" not in r and "@assemblyaiApiKey" not in r
    assert r.rstrip().split("\n## ")[-1].startswith("Permissions")


def test_pagespeed_logo_is_512_and_reproduced_by_its_generator():
    path = STAGE / "bulk-pagespeed-checker" / "logo.png"
    assert test_listing.png_size(path) == (512, 512)
    assert (ROOT / "bulk-pagespeed-checker" / "logo.png").read_bytes() == path.read_bytes()  # moved live 18 Dec, byte for byte
    spec = importlib.util.spec_from_file_location("pslogo", ROOT / "tools" / "make_pagespeed_logo.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.png(m.render()) == path.read_bytes()
