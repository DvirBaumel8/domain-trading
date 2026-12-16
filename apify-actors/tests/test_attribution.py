"""CR-apify-cold-start-pack-2026-12-16 Part A.4 (offline, fixture daily files, fake Store search, no token, no network)."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import apify_attribution as attribution  # noqa: E402

DNS, SITEMAP, SPEED = "bulk-dns-email-auth-checker", "sitemap-url-extractor", "bulk-pagespeed-checker"


def entry(name, *, status="verified", users=0, runs=0, active=0, proof=None, others=0, reviews=0, bound=None):
    o = {"status": status, "owner_runs": None if status != "verified" else 3, "outside_runs": runs if status == "verified" else None,
         "outside_unique_users": users if status == "verified" else None, "active_30d_outside": active if status == "verified" else None}
    if proof is not None:  # files written after the A.5 fix carry these two fields
        o["active_30d_outside_proof"] = proof
        o["active_30d_outside_upper_bound"] = bound if bound is not None else (active if isinstance(active, int) else 1)
    return {"id": f"id-{name}", "name": name, "outside": o, "runs": {"others_all_time": others}, "reviews": {"total": reviews}}


def daily(day, actors):
    return {"date": day, "account": {"username": "looped_kite"}, "actors": actors}


@pytest.fixture
def usage_dir(tmp_path):
    d = tmp_path / "usage"
    d.mkdir()
    files = {
        # last week: written before the A.5 fix (no proof field), so the DNS "1" is unproven; pagespeed unverified
        "2026-12-13": [entry(DNS, active=1, others=5), entry(SITEMAP, users=1, runs=2, active=1, others=3),
                       entry(SPEED, status="unverified")],
        "2026-12-16": [entry(DNS, active=1, others=6), entry(SITEMAP, users=2, runs=3, active=1, others=4), entry(SPEED, status="unverified")],
        # this week: after the fix
        "2026-12-20": [entry(DNS, active="unproven", proof="none", bound=1, others=7),
                       entry(SITEMAP, users=3, runs=6, active=2, proof="outside_runs_in_window", others=9, reviews=1),
                       entry(SPEED, users=1, runs=1, active=0, proof="zero")],
    }
    for day, actors in files.items():
        (d / f"{day}.json").write_text(json.dumps(daily(day, actors)))
    (d / "notes.json").write_text("{}")  # undated files are ignored
    return d


def fake_store(positions, calls=None, fail=()):
    """positions: {query: [(username, name), ...]} in result order."""
    def get_json(url):
        assert url.startswith(attribution.STORE_SEARCH + "?")
        q = re.search(r"search=([^&]+)", url).group(1).replace("+", " ")
        if calls is not None:
            calls.append(url)
        if q in fail:
            raise OSError("network down")
        items = [{"username": u, "name": n} for u, n in positions.get(q, [])]
        return {"data": {"total": len(items), "items": items}}
    return get_json


STORE = fake_store({
    "sitemap": [("apify", "sitemap-extractor"), ("x", "a"), ("y", "b"), ("looped_kite", SITEMAP)],
    "dmarc": [("someone", DNS)] + [("z", f"n{i}") for i in range(10)] + [("looped_kite", DNS)],
})


def rows(report):
    return {r["actor"]: r for r in report["rows"]}


def test_weekly_rows_and_week_over_week_deltas(usage_dir):
    rep = attribution.build(usage_dir, "2026-12-21", get_json=STORE)
    assert (rep["this_week_file"], rep["last_week_file"]) == ("2026-12-20", "2026-12-13")
    r = rows(rep)
    s = r[SITEMAP]
    assert (s["proven_outside_users"], s["proven_outside_runs"], s["active_30d_outside"], s["runs_by_others_all_time"], s["reviews"]) == (3, 6, 2, 9, 1)
    c = s["change_vs_last_week"]
    assert (c["proven_outside_users"], c["proven_outside_runs"], c["runs_by_others_all_time"], c["reviews"]) == (2, 4, 6, 1)
    assert c["active_30d_outside"] is None  # last week's "1" had no proof field: unproven, so no delta
    assert r[SPEED]["proven_outside_users"] == 1 and r[SPEED]["change_vs_last_week"]["proven_outside_users"] is None  # last week unverified


def test_unproven_one_is_never_counted_as_an_outside_user(usage_dir):
    r = rows(attribution.build(usage_dir, "2026-12-21", get_json=None))
    d = r[DNS]
    assert d["active_30d_outside"] == "unproven" and d["proven_outside_users"] == 0
    assert d["change_vs_last_week"]["active_30d_outside"] is None
    total = sum(x["proven_outside_users"] or 0 for x in r.values())
    assert total == 4  # 0 (DNS, unproven 1) + 3 (sitemap) + 1 (pagespeed)


@pytest.mark.parametrize("o,want", [
    ({"status": "verified", "active_30d_outside": 1}, "unproven"),  # old file, no proof field
    ({"status": "verified", "active_30d_outside": 0}, 0),
    ({"status": "verified", "active_30d_outside": "unproven", "active_30d_outside_proof": "none"}, "unproven"),
    ({"status": "verified", "active_30d_outside": 2, "active_30d_outside_proof": "owner_subtracted"}, 2),
    ({"status": "verified", "active_30d_outside": 2, "active_30d_outside_proof": "outside_runs_in_window"}, 2),
    ({"status": "verified", "active_30d_outside": 2, "active_30d_outside_proof": "none"}, "unproven"),
    ({"status": "unverified", "active_30d_outside": None}, None),
])
def test_active_30d_count_rule(o, want):
    assert attribution.active_30d({"outside": o}) == want


def test_store_rank_and_rank_change_vs_last_weekly_file(usage_dir, tmp_path):
    out = tmp_path / "attribution"
    out.mkdir()
    (out / "2026-12-14.json").write_text(json.dumps({"rows": [{"actor": SITEMAP, "ranks": {"sitemap": 9, "sitemap extractor": None}}]}))
    calls = []
    path = attribution.run(usage_dir, out, None, "2026-12-21", fake_store({
        "sitemap": [("x", "a"), ("y", "b"), ("z", "c"), ("looped_kite", SITEMAP)]}, calls))
    rep = json.loads((out / "2026-12-21.json").read_text())
    s = rows(rep)[SITEMAP]
    assert s["ranks"] == {"sitemap": 4, "sitemap extractor": None, "url extractor": None}
    assert s["change_vs_last_week"]["ranks_up"] == {"sitemap": 5, "sitemap extractor": None, "url extractor": None}
    assert len(calls) == 9 and all("limit=100" in u for u in calls)  # 3 actors x 3 queries, one GET each
    assert path.name == "2026-12-21.md"


def test_rank_matches_owner_and_name_only(usage_dir):
    r = rows(attribution.build(usage_dir, "2026-12-21", get_json=STORE))
    assert r[DNS]["ranks"]["dmarc"] == 12  # a same-named actor of another user at #1 is not ours


def test_failed_store_search_gives_null_rank_and_a_note(usage_dir):
    rep = attribution.build(usage_dir, "2026-12-21", get_json=fake_store({}, fail={"sitemap"}))
    assert rows(rep)[SITEMAP]["ranks"]["sitemap"] is None
    assert any("sitemap" in n and "OSError" in n for n in rep["notes"])


def test_no_rank_makes_no_call(usage_dir, tmp_path, monkeypatch):
    def boom(url):
        raise AssertionError("network used")
    monkeypatch.setattr(attribution, "http_get_json", boom)
    assert attribution.main(["--usage", str(usage_dir), "--out", str(tmp_path / "o"), "--date", "2026-12-21", "--no-rank"], get_json=boom) == 0
    rep = json.loads((tmp_path / "o" / "2026-12-21.json").read_text())
    assert all(v is None for r in rep["rows"] for v in r["ranks"].values())


def test_change_log_lines(usage_dir, tmp_path):
    log = tmp_path / "changes.md"
    log.write_text("# log\n\n| Date | Actor | Change |\n|---|---|---|\n"
                   f"| 2026-12-14 | {SITEMAP} | new title and SEO text |\n"
                   f"| 2026-12-17 | {DNS} | README rewrite |\n"
                   "| not a date | x | y |\n")
    rep = attribution.build(usage_dir, "2026-12-21", changes=attribution.read_changes(log), get_json=None)
    lines = [c["line"] for c in rep["changes"]]
    assert lines[0].startswith(f'after change "new title and SEO text" on {SITEMAP} (2026-12-14): outside users went from 1 to 3')
    assert "day 7" in lines[0]
    assert lines[1].startswith(f'after change "README rewrite" on {DNS} (2026-12-17): outside users went from 0 to 0')  # unproven 1s not counted
    assert len(lines) == 2
    md = attribution.markdown(rep)
    assert lines[0] in md and "unproven" in md and "| sitemap-url-extractor | 3 (+2) | 6 (+4) |" in md


def test_change_before_any_daily_file_says_unknown(usage_dir, tmp_path):
    log = tmp_path / "c.md"
    log.write_text(f"| 2026-12-01 | {SITEMAP} | first listing |\n")
    rep = attribution.build(usage_dir, "2026-12-21", changes=attribution.read_changes(log), get_json=None)
    assert "outside users went from unknown to 3" in rep["changes"][0]["line"]


def test_repo_change_log_parses_and_has_the_table():
    path = ROOT.parent / "docs" / "requests" / "apify-listing-changes.md"
    assert "| Date | Actor | Change |" in path.read_text()
    for c in attribution.read_changes(path):
        assert c["actor"] in attribution.TARGET_QUERIES


def test_no_daily_file_writes_nothing(tmp_path, capsys):
    out = tmp_path / "out"
    assert attribution.main(["--usage", str(tmp_path / "none"), "--out", str(out), "--no-rank"]) == 1
    assert not out.exists() and "not written" in capsys.readouterr().err
    assert attribution.main(["--usage", str(tmp_path), "--out", str(out), "--date", "21-12-2026"]) == 2


def test_report_uses_no_token_and_only_get():
    src = (ROOT / "tools" / "apify_attribution.py").read_text()
    assert "APIFY_TOKEN" not in src and "Authorization" not in src and "environ" not in src
    assert 'method="GET"' in src and not re.search(r'method="(POST|PUT|DELETE|PATCH)"', src)


def test_usage_workflow_runs_the_weekly_step_on_mondays():
    wf = (ROOT.parent / ".github" / "workflows" / "apify-usage.yml").read_text()
    step = wf[wf.index("Weekly attribution report"):wf.index("- name: Commit and push")]
    assert "apify_attribution.py" in step and "date +%u" in step and '= "1"' in step and "Asia/Jerusalem" in step
    assert "--out ../log/attribution" in step and "--usage ../log/usage" in step and "apify-listing-changes.md" in step
    assert "secrets." not in step
    assert wf.index("- name: Collect") < wf.index("Weekly attribution report") < wf.index("git add attribution")
    assert "git push origin apify-usage" in wf
