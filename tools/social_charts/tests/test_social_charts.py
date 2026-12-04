import json
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import REPO, SHADOW_DAYS, make_repo
from PIL import Image

import charts
import render
import sources as S

ASOF = "2026-12-04"
FORBIDDEN = ("floor", "walk", "token", "key")


def go(repo, out, *extra):
    assert render.main(["--out", str(out), "--asof", ASOF, "--repo", str(repo), "--no-video", *extra]) == 0
    return json.loads((Path(out) / "summary.json").read_text())


def sidecars(out):
    return sorted(Path(out).rglob("*.png.json"))


def values_of(side):
    return {v["id"]: v for v in side["values"]}


# ---- 1. sizes ----

def test_sizes(fixture_repo, tmp_path):
    summary = go(fixture_repo, tmp_path / "o")
    pngs = list((tmp_path / "o").rglob("*.png"))
    assert len(pngs) == 2 + 2 + 2 * 3  # 3 priced domains of 4
    for p in pngs:
        want = tuple(int(x) for x in p.stem.rsplit("-", 1)[1].split("x"))
        assert Image.open(p).size == want
        assert Path(str(p) + ".json").exists()
    assert [s["domain"] for s in summary["skipped_cards"]] == ["d.com"]


def test_video(fixture_repo, tmp_path, has_ffmpeg):
    if not has_ffmpeg:
        pytest.skip("ffmpeg absent")
    out = tmp_path / "o"
    assert render.main(["--out", str(out), "--asof", ASOF, "--repo", str(fixture_repo)]) == 0
    mp4 = out / "bots-at-work-1600x900.mp4"
    assert mp4.exists() and Path(str(mp4) + ".json").exists()
    if shutil.which("ffprobe"):
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,pix_fmt,codec_name:format=duration",
                            "-of", "json", str(mp4)], capture_output=True, text=True, check=True)
        d = json.loads(r.stdout)
        s = d["streams"][0]
        assert (s["width"], s["height"], s["pix_fmt"], s["codec_name"]) == (1600, 900, "yuv420p", "h264")
        assert 10 <= float(d["format"]["duration"]) <= 20
    png = Image.open(out / "bots-at-work-1600x900.png")
    side = json.loads((out / "bots-at-work-1600x900.png.json").read_text())
    assert json.loads(Path(str(mp4) + ".json").read_text())["values"] == side["values"]
    assert png.size == (1600, 900)


def test_last_video_frame_equals_png(fixture_repo, tmp_path):
    import datetime as dt
    D, _ = render.load(fixture_repo, dt.date.fromisoformat(ASOF))
    n = len(D["bot_weeks"])
    full = charts.bots(1600, 900, D)[0]
    last = charts.bots(1600, 900, D, float(n))[0]
    half = charts.bots(1600, 900, D, n / 2)[0]
    assert full.final().tobytes() == last.final().tobytes()
    assert full.final().tobytes() != half.final().tobytes()


# ---- 2. provenance ----

def drawn_by_renderer(repo, name):
    import datetime as dt
    D, _ = render.load(repo, dt.date.fromisoformat(ASOF))
    w, h = (int(x) for x in name.rsplit("-", 1)[1].removesuffix(".png").split("x"))
    if name.startswith("portfolio"):
        return charts.portfolio(w, h, D)[0].drawn
    if name.startswith("bots"):
        return charts.bots(w, h, D)[0].drawn
    dom = name.removeprefix("domain-card-").rsplit("-", 1)[0]
    dollars, line = D["prices"][dom]
    pv = S.file_value(f"price_{dom}", "x", dollars, "dollars", "docs/internal/pricing.md", f"line {line}")
    disp = next(d["display_name"] for d in D["state"]["domains"] if d["domain"] == dom)
    return charts.card(w, h, D, dom, disp, pv, dollars)[0].drawn


def test_provenance_covers_everything(fixture_repo, tmp_path):
    go(fixture_repo, tmp_path / "o")
    lines = (fixture_repo / "docs/internal/pricing.md").read_text().splitlines()
    state = json.loads((fixture_repo / "data/state.json").read_text())
    for sc in sidecars(tmp_path / "o"):
        side = json.loads(sc.read_text())
        assert set(side) >= {"image", "size", "asof", "generated_by", "values", "missing", "dropped"}
        ids = [v["id"] for v in side["values"]]
        assert ids == list(dict.fromkeys(drawn_by_renderer(fixture_repo, side["image"])))
        assert len(set(ids)) == len(ids) and ids
        for v in side["values"]:
            src = v["source"]
            assert src["path"] and src["locator"]
            if src["kind"] == "file":
                assert (fixture_repo / src["path"]).exists()
            elif src["kind"] == "shadow-log":
                day = src["path"].split("runs/")[1].removesuffix(".json")
                assert day in SHADOW_DAYS
            if v["id"].startswith("price_"):
                n = int(src["locator"].split("line ")[1].split()[0])
                dom = v["id"].removeprefix("price_")
                assert dom in lines[n - 1] or dom.split(".")[0] in lines[n - 1]
                assert f"${v['value']:,}" in lines[n - 1]
            if v["id"].startswith("read_") or v["id"].startswith("checked_"):
                day = v["id"].split("_", 1)[1]
                f = SHADOW_DAYS[day]["files"]
                want = sum(x["counts"]["read"] for x in f.values()) if v["id"].startswith("read_") \
                    else sum(x["checked"] for x in f.values())
                assert v["value"] == want
            if v["id"].startswith("spent_"):
                end = v["source"]["locator"].rsplit("<= ", 1)[1]
                assert v["value"] == -sum(r["amount_cents"] for r in state["ledger"] if r["date"] <= end)
            if v["id"].startswith("held_"):
                end = v["source"]["locator"].rsplit("<= ", 1)[1]
                assert v["value"] == sum(1 for r in state["ledger"] if r["type"] == "purchase" and r["date"] <= end)


# ---- 3. missing sources ----

def test_missing_pricing(fixture_repo, tmp_path):
    (fixture_repo / "docs/internal/pricing.md").unlink()
    s = go(fixture_repo, tmp_path / "o")
    assert s["sources"]["docs/internal/pricing.md"] == "missing"
    assert not list((tmp_path / "o").glob("cards/*.png"))
    assert len(s["skipped_cards"]) == 4
    side = json.loads((tmp_path / "o/portfolio-weekly-1080x1080.png.json").read_text())
    assert {"what": "listed value", "reason": "not stored (no priced table in pricing.md)"} in side["missing"]
    assert "listed_value" not in values_of(side)


def test_missing_shadow_log(tmp_path):
    repo = make_repo(tmp_path / "r", shadow=False)
    s = go(repo, tmp_path / "o")
    assert s["sources"]["shadow-log (origin/shadow-log runs)"] == "missing"
    side = json.loads((tmp_path / "o/bots-at-work-1600x900.png.json").read_text())
    assert any(m["reason"] == "shadow-log not available" for m in side["missing"])
    assert not [i for i in values_of(side) if i.startswith(("read_", "checked_"))]


def test_empty_domains(fixture_repo, tmp_path):
    (fixture_repo / "data/state.json").write_text(json.dumps({"domains": [], "ledger": []}))
    s = go(fixture_repo, tmp_path / "o")
    assert s["sources"]["data/state.json"] == "empty"
    by = {c["name"]: c for c in s["charts"]}
    assert by["portfolio-weekly-1080x1080.png"]["status"] == "skipped"
    assert not list((tmp_path / "o").glob("portfolio*"))
    assert (tmp_path / "o/bots-at-work-1600x900.png").exists()


def test_no_state_file(fixture_repo, tmp_path):
    (fixture_repo / "data/state.json").unlink()
    s = go(fixture_repo, tmp_path / "o")
    assert s["sources"]["data/state.json"] == "missing"


def test_not_a_git_repo(tmp_path):
    (tmp_path / "r/data").mkdir(parents=True)
    s = go(tmp_path / "r", tmp_path / "o")
    assert s["sources"]["git log (commits per week)"] == "missing"
    assert all(c["status"] == "skipped" for c in s["charts"])


def test_ffmpeg_hidden(fixture_repo, tmp_path, monkeypatch):
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "git").symlink_to(shutil.which("git"))
    monkeypatch.setenv("PATH", str(bindir))
    out = tmp_path / "o"
    assert render.main(["--out", str(out), "--asof", ASOF, "--repo", str(fixture_repo)]) == 0
    s = json.loads((out / "summary.json").read_text())
    v = next(c for c in s["charts"] if c["name"].endswith(".mp4"))
    assert v["status"] == "skipped" and "ffmpeg" in v["reason"]
    assert not list(out.glob("*.mp4"))


def test_views_file(fixture_repo, tmp_path):
    (fixture_repo / "data/afternic-views.json").write_text(json.dumps(
        {"checked_at": "2026-12-03", "listings": [{"domain": "a.com", "views": 7}, {"domain": "b.com", "views": 5}]}))
    s = go(fixture_repo, tmp_path / "o")
    assert s["sources"]["data/afternic-views.json"] == "real"
    side = json.loads((tmp_path / "o/portfolio-weekly-1600x900.png.json").read_text())
    assert values_of(side)["views_total"]["value"] == 12
    assert not any(m["what"] == "views" for m in side["missing"])


def test_views_missing_is_said(fixture_repo, tmp_path):
    go(fixture_repo, tmp_path / "o")
    side = json.loads((tmp_path / "o/portfolio-weekly-1600x900.png.json").read_text())
    assert {"what": "views", "reason": "not stored in repo"} in side["missing"]


# ---- 4. golden ----

def test_golden_fixture(fixture_repo, tmp_path):
    go(fixture_repo, tmp_path / "o")
    v = values_of(json.loads((tmp_path / "o/portfolio-weekly-1600x900.png.json").read_text()))
    held = [v[f"held_2026-W{w}"]["value"] for w in range(40, 50)]
    spent = [v[f"spent_2026-W{w}"]["value"] for w in range(40, 50)]
    assert held == [1, 2, 2, 3, 3, 4, 4, 4, 4, 4]
    assert spent == [1000, 1500, 1500, 2200, 2500, 2750, 2750, 2750, 2750, 2750]
    assert v["listed_value"]["value"] == 1488 * 2 + 2488
    b = values_of(json.loads((tmp_path / "o/bots-at-work-1600x900.png.json").read_text()))
    assert b["commits_2026-W48_Gavriel"]["value"] == 2
    assert b["commits_2026-W48_DOM Architect"]["value"] == 1
    assert b["commits_2026-W48_total"]["value"] == 3
    assert b["commits_2026-W49_Claude"]["value"] == 1
    assert b["commits_2026-W49_Dvir"]["value"] == 1
    assert b["commits_8w_total"]["value"] == 5
    assert b["requests_filed"]["value"] == 3
    assert b["checked_2026-11-30"]["value"] == 40 + 5
    assert b["read_2026-11-30"]["value"] == 1030 + 500
    assert "checked_2026-11-19" not in b and len([k for k in b if k.startswith("checked_")]) == 11


def test_golden_real_repo(tmp_path):
    out = tmp_path / "o"
    assert render.main(["--out", str(out), "--asof", ASOF, "--repo", str(REPO), "--no-video"]) == 0
    v = values_of(json.loads((out / "portfolio-weekly-1080x1080.png.json").read_text()))
    assert v["spent_2026-W49"]["value"] == 1373 + 1108 + 1108 + 1108 + 2419 + 499 == 7615
    assert v["held_2026-W41"]["value"] == 4
    assert v["held_2026-W49"]["value"] == 5
    assert v["listed_value"]["value"] == 8440


# ---- 5. no secrets ----

def test_no_secret_words(fixture_repo, tmp_path):
    go(fixture_repo, tmp_path / "o")
    for sc in sidecars(tmp_path / "o"):
        assert not [w for w in FORBIDDEN if w in sc.read_text().lower()], sc
    import datetime as dt
    D, _ = render.load(fixture_repo, dt.date.fromisoformat(ASOF))
    for c in (charts.portfolio(1080, 1080, D)[0], charts.bots(1600, 900, D)[0], charts.bots(1080, 1080, D)[0]):
        assert not [w for w in FORBIDDEN if any(w in t.lower() for t in c.texts)]
    pv = S.file_value("price_a.com", "x", 1488, "dollars", "docs/internal/pricing.md", "line 5")
    c = charts.card(1080, 1080, D, "a.com", "A.com", pv, 1488)[0]
    assert not [w for w in FORBIDDEN if any(w in t.lower() for t in c.texts)]


def test_min_font_size():
    from canvas import Canvas
    for w, h in ((1080, 1080), (1600, 900)):
        c = Canvas(w, h)
        assert c.fs(0.024) >= 22 and c.fs(0.05) >= 0.035 * min(w, h)


# ---- 6. determinism ----

def test_deterministic(fixture_repo, tmp_path):
    go(fixture_repo, tmp_path / "a")
    go(fixture_repo, tmp_path / "b")
    for sc in sidecars(tmp_path / "a") + [tmp_path / "a/summary.json"]:
        other = tmp_path / "b" / sc.relative_to(tmp_path / "a")
        assert sc.read_bytes() == other.read_bytes()
