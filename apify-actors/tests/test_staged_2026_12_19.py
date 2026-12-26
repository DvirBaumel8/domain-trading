"""Staged actor changes of 19 Dec 2026 (offline, $0): proposals/pass1-sweep-2026-12-19/ (S6) and
proposals/pass2-customer-eye-2026-12-19/ (P1-Apify).

1. Every staged file is under its stage folder, no staged path selects a live actor for a rebuild, and the stages are not actors.
2. Each README names every staged file with its live source path.
3. The staged actor suites pass in a temporary overlay (live actor folder + staged files), as they will after a move.
4. The 8 icons: 512x512 RGBA PNGs at each actor's own icon path; with Pillow present, the generator reproduces them byte for
   byte and they follow the spec (transparent rounded corners, navy field).
A stage folder may be removed after its move: its tests then skip.
"""
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PASS1 = ROOT / "proposals" / "pass1-sweep-2026-12-19"
PASS2 = ROOT / "proposals" / "pass2-customer-eye-2026-12-19"
STAGES = [s for s in (PASS1, PASS2) if s.exists()]
sys.path.insert(0, str(ROOT / "tools"))
import apify_changed as changed  # noqa: E402

STORE8 = ["bulk-dns-email-auth-checker", "bulk-domain-availability-checker", "domain-checkup-report", "sitemap-url-extractor",
          "broken-link-auditor", "bulk-pagespeed-checker", "ai-brand-mention-check", "podcast-transcriber"]
ICON_REL = {a: (".actor/icon.png" if a == "ai-brand-mention-check" else "logo.png") for a in STORE8}


def files(stage):
    return sorted(p for p in stage.rglob("*") if p.is_file() and "__pycache__" not in p.parts)


def rel(p):
    return str(p.relative_to(ROOT.parent))


@pytest.mark.parametrize("stage", STAGES, ids=lambda s: s.name)
def test_staged_paths_select_no_live_actor_and_the_stage_is_not_an_actor(stage):
    rels = [rel(p) for p in files(stage)]
    assert rels and all(r.startswith(f"apify-actors/proposals/{stage.name}/") for r in rels)
    assert changed.select(rels) == []
    assert not list(stage.glob(".actor")) and "proposals" not in {p.parent.parent.name for p in ROOT.glob("*/.actor/actor.json")}


@pytest.mark.parametrize("stage", STAGES, ids=lambda s: s.name)
def test_readme_lists_every_staged_actor_file_with_its_live_path(stage):
    readme = (stage / "README.md").read_text()
    for p in files(stage):
        parts = p.relative_to(stage).parts
        if len(parts) < 2 or parts[0] not in STORE8:
            continue
        actor, sub = parts[0], "/".join(parts[1:])
        if sub == "store-categories.json":
            assert "store-categories.json" in readme
            continue
        assert sub.split("/")[-1] in readme, f"{actor}/{sub} not in README"
        if not sub.endswith("logo.png"):
            assert f"apify-actors/{actor}/" in readme, actor


def overlay(actor, stage, tmp_path):
    work = tmp_path / actor
    shutil.copytree(ROOT / actor, work, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    for p in (stage / actor).rglob("*"):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".png" and p.name != "store-categories.json":
            dst = work / p.relative_to(stage / actor)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dst)
    return work


def run_suite(work, targets):
    env = dict(os.environ, REPO_ROOT=str(ROOT.parent), PYTHONDONTWRITEBYTECODE="1")
    res = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *targets], cwd=work, env=env,
                         capture_output=True, text=True, timeout=900)
    assert res.returncode == 0, res.stdout[-3000:] + res.stderr[-2000:]


OVERLAYS = []  # both staged actors went live and were superseded (podcast-transcriber 25 Dec, ai-brand-mention-check 26 Dec 2026: paid plans only)


@pytest.mark.parametrize("stage,actor", OVERLAYS, ids=lambda v: v if isinstance(v, str) else v.name)
def test_staged_actor_suite_passes_in_an_overlay(stage, actor, tmp_path):
    work = overlay(actor, stage, tmp_path)
    # Staged code: the whole suite. Staged text only: the tests that read the customer files.
    targets = ["tests"] if (stage / actor / "src").exists() else sorted(
        str(f.relative_to(work)) for f in (work / "tests").glob("test_*.py") if re.search(r"README|actor\.json|input_schema", f.read_text()))
    assert targets
    run_suite(work, targets)


@pytest.mark.skipif(not PASS1.exists(), reason="stage moved")
def test_pass1_s6_changes_only_the_version_label():
    live = json.loads((ROOT / "ai-brand-mention-check" / ".actor" / "actor.json").read_text())
    staged = json.loads((PASS1 / "ai-brand-mention-check" / ".actor" / "actor.json").read_text())
    assert staged["version"] == "0.2" and {k: v for k, v in staged.items() if k != "version"} == {k: v for k, v in live.items() if k != "version"}


@pytest.mark.skipif(not PASS2.exists(), reason="stage moved")
def test_pass2_text_rules():
    a = PASS2 / "ai-brand-mention-check"
    actor = json.loads((a / ".actor" / "actor.json").read_text())
    line = "Free Apify plan: 1 answer only (1 question, 1 engine), not charged."
    assert line in actor["description"] and len(actor["description"]) <= 300 and actor["version"] == "0.2"
    readme = (a / "README.md").read_text()
    assert line in readme.split("\n\n")[1] and "Starter plan: $60.00 per 1,000 result rows" in readme and "cheapest tier" in readme
    for f in ("README.md", ".actor/input_schema.json", "src/summary.py"):
        assert "low-cost" not in (a / f).read_text(), f
    engines = json.loads((a / ".actor" / "input_schema.json").read_text())["properties"]["engines"]
    assert engines["title"] == "Engines" and "Free Apify plan" in engines["description"]
    p = json.loads((PASS2 / "podcast-transcriber" / ".actor" / "actor.json").read_text())
    assert p["seoTitle"] == "Podcast Transcriber: RSS to Text, SRT and Summary" and len(p["seoTitle"]) <= 60
    assert p["seoDescription"].startswith("Transcribe podcast episodes from an RSS feed, Apple Podcasts link or audio URL.") and len(p["seoDescription"]) <= 160
    assert json.loads((PASS2 / "podcast-transcriber" / "store-categories.json").read_text())["categories"] == ["AI", "AUTOMATION"]
    assert not re.search(r"https?://", (PASS2 / "VISUALS-PLAN.md").read_text())  # no outside links


def ihdr(path):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR"
    w, h, depth, ctype = struct.unpack(">IIBB", data[16:26])
    return w, h, depth, ctype


@pytest.mark.skipif(not PASS2.exists(), reason="stage moved")
@pytest.mark.parametrize("actor", STORE8)
def test_icon_is_512_rgba_at_the_actors_own_path(actor):
    assert ihdr(PASS2 / actor / ICON_REL[actor]) == (512, 512, 8, 6)


@pytest.mark.skipif(not PASS2.exists(), reason="stage moved")
def test_icon_generator_reproduces_the_icons_and_follows_the_spec(tmp_path):
    pil = pytest.importorskip("PIL.Image")
    import importlib.util
    spec = importlib.util.spec_from_file_location("make_icons", PASS2 / "make_icons.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert (m.SIZE, m.RADIUS, m.NAVY[:3], m.WHITE[:3], m.ACCENT[:3]) == (512, 96, (15, 30, 61), (255, 255, 255), (59, 130, 246))
    m.main(tmp_path)
    for actor in STORE8:
        assert (tmp_path / actor / ICON_REL[actor]).read_bytes() == (PASS2 / actor / ICON_REL[actor]).read_bytes(), actor
        img = pil.open(PASS2 / actor / ICON_REL[actor]).convert("RGBA")
        assert img.getpixel((2, 2))[3] == 0 and img.getpixel((509, 509))[3] == 0  # rounded corners
        assert img.getpixel((256, 12)) == m.NAVY  # the field
        colors = {c for _, c in img.getcolors(512 * 512)}
        assert m.ACCENT in colors and m.WHITE in colors
