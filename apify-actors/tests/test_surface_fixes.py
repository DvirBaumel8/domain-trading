"""CR-apify-free-sample-and-surface-fixes-2026-12-17 (offline, $0): customer-surface lints over all 12 actors, and the
staged fixes under proposals/surface-fixes-2026-12-17/.

Two lints, each run in three views of the 12 actors:
- "prefix": the frozen pre-fix files (tests/fixtures/surface-fixes-prefix/, as at 2249ad23, the commit before the fixes),
  over the live folders; must find the known problems. It does not depend on the live folders still holding the flaws.
- "staged": the live file, or its staged copy when there is one; must be clean.
- "live": the live folders alone; must be either still pre-fix or clean (so the tests pass before and after the move).
The stage folder may be removed after the move: every test here then reads the live folders (which hold the fixes).
1. Real-domain lint: no real third-party domain (a token on a real IANA TLD) and no bare `rentguitar` in any customer
   text: README.md, .actor/input_schema.json, .actor/dataset_schema.json, openapi.json, openapi.public.json.
2. Free-plan disclosure lint: an actor whose src/ applies a free-plan or no-own-key cap states it, with the number from
   the code constant, in the top-level input-schema description (with "not by", who sets it) and in the README.
The staged actor suites run in a temporary overlay (live actor folder + staged files), as they will after the move.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from test_cold_start_pack import real_domains

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "proposals" / "surface-fixes-2026-12-17"
PREFIX = Path(__file__).resolve().parent / "fixtures" / "surface-fixes-prefix"  # frozen pre-fix files, as at 2249ad23
sys.path.insert(0, str(ROOT / "tools"))
import apify_changed as changed  # noqa: E402

ACTORS12 = ["ai-brand-mention-check", "broken-link-auditor", "bulk-dns-email-auth-checker", "bulk-domain-availability-checker",
            "bulk-pagespeed-checker", "domain-checkup-report", "podcast-transcriber", "rapidapi-bulk-dns-email-auth-checker",
            "rapidapi-bulk-domain-availability-checker", "rapidapi-sitemap-url-extractor", "sitemap-url-extractor",
            "wayback-domain-history"]
SURFACE = ["README.md", ".actor/input_schema.json", ".actor/dataset_schema.json", "openapi.json", "openapi.public.json"]

# Real domains that stay, each with its reason. Keep this list small.
ALLOWED_REAL = {
    "www.iana.org": "the RDAP bootstrap file is linked as the data source",
    "developers.cloudflare.com": "resolver documentation link (DNS actors)",
    "security.cloudflare-dns.com": "the named DNS-over-HTTPS resolver",
    "www.archive.org": "podcast public-domain sample audio",
    "archive.org": "the Wayback Machine is the data source",
    "dan.com": "a parking service name in a dataset field description",
    "actor.fail": "a code name (Actor.fail), not a domain",
    "a.iana-servers.net": "example.com's own name servers in an example response",
    "b.iana-servers.net": "example.com's own name servers in an example response",
    "docs.rapidapi.com": "RapidAPI's own docs in the customer OpenAPI file",
    "bulk-domain-availability-checker4.p.rapidapi.com": "the RapidAPI listing's own public host",
    "bulk-dns-email-auth-checker.p.rapidapi.com": "the RapidAPI listing's own public host",
    "sitemap-url-extractor3.p.rapidapi.com": "the RapidAPI listing's own public host",
}
PLACEHOLDER = "examplebrand"  # the one made-up keyword the availability examples use (getexamplebrand.io, examplebrandhq.com)
BARE_KEYWORDS = re.compile(r"(?i)rentguitar")


# Paid Apify plans only since 26 Dec 2026: their staged copies (free sample, 15 free minutes) are history; the live files are read.
PAID_ONLY = {"ai-brand-mention-check", "podcast-transcriber"}


def overlay_root(view, actor=None):
    if view == "staged" and actor in PAID_ONLY:
        return None
    return {"prefix": PREFIX, "staged": STAGE, "live": None}[view]


def resolve(actor, rel, view):
    top = overlay_root(view, actor)
    s = top / actor / rel if top else None
    return s if s is not None and s.exists() else ROOT / actor / rel


def domain_problems(view, actors=ACTORS12):
    out = []
    for actor in actors:
        for rel in SURFACE:
            p = resolve(actor, rel, view)
            if not p.exists():
                continue
            text = p.read_text(encoding="utf-8")
            out += [(actor, rel, d) for d in real_domains(text) if d not in ALLOWED_REAL and PLACEHOLDER not in d]
            out += [(actor, rel, m.lower()) for m in sorted(set(BARE_KEYWORDS.findall(text)))]
    return out


# ---- free-plan disclosure
CAP_CONSTANTS = [  # (constant in src/*.py, what the customer text must state); the first one found wins
    ("FREE_SAMPLE_QUESTIONS", "free"),
    ("FREE_PLAN_MINUTES", "free"),
    ("FREE_MAX_ITEMS", "free"),
    ("DEFAULT_FALLBACK_ROW_CAP", "without"),
    ("DEFAULT_FREE_PLAN_MAX_ROWS", "free"),
]
FREE_SIGNAL = re.compile(r"APIFY_USER_IS_PAYING|is_paying|rapidapi_caps|fallback_row_cap")


def src_text(actor, view):
    files = {p.name: p for p in (ROOT / actor / "src").glob("*.py")}
    top = overlay_root(view, actor)
    if top:
        files.update({p.name: p for p in (top / actor / "src").glob("*.py")})
    return "\n".join(p.read_text() for p in files.values())


def free_cap(actor, view):
    """(number, word) of the free-plan cap the code applies, or None when the actor has none."""
    src = src_text(actor, view)
    if not FREE_SIGNAL.search(src):
        return None
    for const, word in CAP_CONSTANTS:
        m = re.search(rf"(?m)^{const}\s*=\s*(\d+)", src)
        if m:
            return int(m.group(1)), word
    return -1, "free"  # a free-plan check with no constant this lint knows: fail loudly


def states(text, n, word):
    return any(word in s.lower() and re.search(rf"(?<![\d.]){n}(?![\d.])", s) for s in re.split(r"(?<=[.!?])\s+|\n", text))


def disclosure_problems(view, actors=ACTORS12):
    import json
    out = []
    for actor in actors:
        if actor in PAID_ONLY and view != "prefix":
            for rel in (".actor/input_schema.json", "README.md"):
                if "Paid Apify plans only" not in resolve(actor, rel, view).read_text():
                    out.append((actor, rel, 0))
            continue
        cap = free_cap(actor, view)
        if cap is None:
            continue
        n, word = cap
        top = json.loads(resolve(actor, ".actor/input_schema.json", view).read_text()).get("description", "")
        if not states(top, n, word) or "not by" not in top:
            out.append((actor, "input_schema.json description", n))
        if not states(resolve(actor, "README.md", view).read_text(), n, word):
            out.append((actor, "README.md", n))
    return out


def test_real_domain_lint_fails_on_prefix_files():
    found = {d for _a, _r, d in domain_problems("prefix")}
    assert {"asana.com", "getrentguitar.io", "getrentguitar.com", "rentguitarhq.com", "rentguitar", "google.com"} <= found, found


def test_real_domain_lint_passes_on_staged_files():
    assert domain_problems("staged") == []


def test_live_files_are_pre_fix_or_clean():
    # per actor: a live folder still holds its pre-fix files, or it is moved and passes both lints (actors may move one at a time)
    for actor in sorted({p.relative_to(PREFIX).parts[0] for p in prefix_files()}):
        mine = [p for p in prefix_files() if p.relative_to(PREFIX).parts[0] == actor]
        if not all((ROOT / p.relative_to(PREFIX)).read_bytes() == p.read_bytes() for p in mine):
            assert domain_problems("live", [actor]) == [] and disclosure_problems("live", [actor]) == [], actor


def prefix_files():
    return sorted(p for p in PREFIX.rglob("*") if p.is_file())


def test_prefix_fixtures_are_the_pre_fix_copies_of_the_staged_files():
    files = prefix_files()
    assert files and all(p.relative_to(PREFIX).parts[0] in ACTORS12 and "tests" not in p.relative_to(PREFIX).parts for p in files)
    if STAGE.exists():  # one frozen pre-fix copy per staged customer or src file
        staged = {p.relative_to(STAGE) for p in staged_files() if "tests" not in p.relative_to(STAGE).parts}
        assert {p.relative_to(PREFIX) for p in files} == staged


def test_allow_list_is_small_and_explained():
    # 13: the third RapidAPI listing host (sitemap, 22 Dec 2026).
    assert len(ALLOWED_REAL) <= 13 and all(len(why) > 10 for why in ALLOWED_REAL.values())


def test_free_plan_lint_fails_on_prefix_files():
    actors = {a for a, _w, _n in disclosure_problems("prefix")}
    assert {"ai-brand-mention-check", "podcast-transcriber", "bulk-pagespeed-checker", "rapidapi-bulk-dns-email-auth-checker",
            "rapidapi-bulk-domain-availability-checker", "rapidapi-sitemap-url-extractor"} <= actors, actors


def test_free_plan_lint_passes_on_staged_files():
    assert disclosure_problems("staged") == []


def test_free_plan_lint_takes_the_number_from_the_code():
    assert free_cap("bulk-pagespeed-checker", "staged") == (50, "without")
    assert free_cap("rapidapi-sitemap-url-extractor", "staged") == (10, "free")
    assert free_cap("ai-brand-mention-check", "prefix") == (0, "free") and free_cap("ai-brand-mention-check", "staged") == (1, "free")
    assert free_cap("ai-brand-mention-check", "live") in {(0, "free"), (1, "free")}  # pre-fix before the move, 1 after
    assert free_cap("wayback-domain-history", "staged") is None
    assert states("On the free plan a run asks 1 question.", 1, "free") and not states("Free runs check 10 rows.", 1, "free")


# ---- staged files: where they are and what they change
def staged_files():
    return sorted(p for p in STAGE.rglob("*") if p.is_file() and "__pycache__" not in p.parts) if STAGE.exists() else []


def test_staged_files_mirror_live_paths_and_never_select_a_live_actor():
    files = staged_files()
    if not STAGE.exists():
        pytest.skip("stage folder removed after the move")
    assert files
    for p in files:
        actor, rel = p.relative_to(STAGE).parts[0], Path(*p.relative_to(STAGE).parts[1:])
        assert actor in ACTORS12, p
        assert (ROOT / actor / rel).exists() or rel.parts[0] == "tests", p  # only new test files are new
    rels = [str(p.relative_to(ROOT.parent)) for p in files]
    assert all(r.startswith("apify-actors/proposals/") for r in rels) and changed.select(rels) == []


def test_podcast_staged_schema_and_readme():
    import json
    s = json.loads(resolve("podcast-transcriber", ".actor/input_schema.json", "staged").read_text())
    assert "Paid Apify plans only" in s["description"] and "not by Apify" in s["description"]
    assert "prefill" not in s["properties"]["confirmRights"] and "confirmRights" in s["required"]
    readme = resolve("podcast-transcriber", "README.md", "staged").read_text()
    assert "Paid Apify plans only" in readme and "@assemblyaiApiKey" not in readme and "Deploying from the repo" not in readme
    assert readme.split("\n## ")[-1].startswith("Permissions")  # the README still ends with Permissions
    assert '"confirmRights": true' in readme  # an API caller must send it: the example is a call, not a pre-ticked box


def test_staged_public_openapi_is_generated_from_the_staged_upstream():
    import importlib.util
    spec = importlib.util.spec_from_file_location("rapidapi_public_openapi", ROOT / "tools" / "rapidapi_public_openapi.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    name = "rapidapi-bulk-domain-availability-checker"
    m.ROOT = STAGE if (STAGE / name / "openapi.json").exists() else ROOT
    assert resolve(name, "openapi.public.json", "staged").read_text() == m.render(name)


# ---- the staged actor suites, run in an overlay of the live folder
# Moved live and since superseded by a newer move (CR-apify-step2, 21 Dec 2026: pass 2 text; domain-checkup-report: Store titles, 26 Dec 2026): their staged copies are older
# than the live folder, so overlaying them would test stale text. The lints above still read them.
SUPERSEDED = {"ai-brand-mention-check", "podcast-transcriber", "domain-checkup-report"}
OVERLAY_ACTORS = sorted(({p.relative_to(STAGE).parts[0] for p in staged_files()} & set(ACTORS12)) - SUPERSEDED)


@pytest.mark.parametrize("actor", OVERLAY_ACTORS)
def test_staged_actor_suite_passes_in_an_overlay(actor, tmp_path):
    work = tmp_path / actor
    shutil.copytree(ROOT / actor, work, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    for p in (STAGE / actor).rglob("*"):
        if p.is_file() and "__pycache__" not in p.parts:
            dst = work / p.relative_to(STAGE / actor)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dst)
    # Staged code: the whole suite. Staged text only: the test files that read the customer files (the full live suite
    # runs in its own CI step; its timing tests are not this CR's to re-run under load).
    targets = ["tests"]
    if not (STAGE / actor / "src").exists():
        targets = sorted(str(f.relative_to(work)) for f in (work / "tests").glob("test_*.py")
                         if re.search(r"README|input_schema|dataset_schema|openapi|live_listing_snapshot", f.read_text()))
        assert targets, f"{actor}: no test reads its customer files"
    env = dict(os.environ, REPO_ROOT=str(ROOT.parent), PYTHONDONTWRITEBYTECODE="1")
    res = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *targets], cwd=work, env=env,
                         capture_output=True, text=True, timeout=900)
    assert res.returncode == 0, res.stdout[-3000:] + res.stderr[-2000:]
