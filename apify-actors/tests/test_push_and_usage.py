"""CR-130 contract (offline): private-only push guard, push workflow shape, CR-127 Part B usage job."""
import importlib.util
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import apify_guard as guard  # noqa: E402
import apify_usage as usage  # noqa: E402
import apify_memory as memory  # noqa: E402
import apify_baseline as baseline  # noqa: E402
import apify_changed as changed  # noqa: E402
import apify_env_fill as env_fill  # noqa: E402
import apify_push_source as push_source  # noqa: E402

NOW = datetime(2026, 11, 27, 6, 0, tzinfo=timezone.utc)
MEM = {"defaultRunOptions": {"memoryMbytes": 256}}
RAPIDAPI = {"rapidapi-bulk-domain-availability-checker", "rapidapi-bulk-dns-email-auth-checker"}  # manual private push only
PRIVATE = {"wayback-domain-history"} | RAPIDAPI
LIVE = {"bulk-domain-availability-checker", "sitemap-url-extractor", "broken-link-auditor", "domain-checkup-report", "podcast-transcriber",
        "bulk-dns-email-auth-checker", "ai-brand-mention-check", "bulk-pagespeed-checker"}
MANUAL_ONLY = {"podcast-transcriber", "ai-brand-mention-check", "bulk-pagespeed-checker"}  # live, never rebuilt by a merge


# ---- post-push guard
def test_guard_ok_for_private_unpriced():
    assert guard.problems({"id": "a", "isPublic": False, "pricingInfos": [], **MEM}) == []


def test_guard_fails_on_public():
    assert guard.problems({"isPublic": True, **MEM})


@pytest.mark.parametrize("extra", [
    {"pricingInfos": [{"pricingModel": "FREE"}]},
    {"pricingInfos": [{"pricingModel": "PAY_PER_EVENT"}]},
    {"actorPricing": {"x": 1}},
])
def test_guard_fails_on_any_pricing(extra):
    assert guard.problems({"isPublic": False, **MEM, **extra})


def test_guard_main_fails_without_leaking_token(monkeypatch, capsys):
    monkeypatch.setenv("APIFY_TOKEN", "sekret-token")
    assert guard.main(["wayback-domain-history"], fetch_fn=lambda n, t: {"id": "x", "name": n, "isPublic": True, **MEM}) == 1
    out = capsys.readouterr()
    assert "sekret-token" not in out.out + out.err


def _http404(url):
    import urllib.error
    return urllib.error.HTTPError(url, 404, "Not Found", {}, None)


def test_guard_fetch_falls_back_to_username_on_404():
    calls = []

    def fake_get(path, token):
        calls.append(path)
        if path.startswith("/v2/acts/me~"):
            raise _http404(path)
        if path == "/v2/users/me":
            return {"username": "someuser"}
        return {"id": "x", "isPublic": False}

    assert guard.fetch("broken-link-auditor", "tok", get_fn=fake_get)["id"] == "x"
    assert calls == ["/v2/acts/me~broken-link-auditor", "/v2/users/me", "/v2/acts/someuser~broken-link-auditor"]


def test_guard_fetch_does_not_mask_other_errors():
    import urllib.error

    def fake_get(path, token):
        raise urllib.error.HTTPError(path, 500, "boom", {}, None)

    with pytest.raises(urllib.error.HTTPError):
        guard.fetch("broken-link-auditor", "tok", get_fn=fake_get)


def test_guard_private_path_rejects_live_and_unknown_actors(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    for n in ("sitemap-url-extractor", "broken-link-auditor", "domain-checkup-report", "not-an-actor"):
        assert guard.main([n], fetch_fn=lambda n, t: {}) == 2


def test_allow_lists():
    assert set(guard.PRIVATE) == PRIVATE
    assert set(guard.LIVE) == LIVE
    assert not set(guard.PRIVATE) & set(guard.LIVE)
    assert guard.LIVE_TIMEOUTS == {"broken-link-auditor": 7200, "podcast-transcriber": 7200}


# ---- live guard
PRICED = [{"pricingModel": "PAY_PER_EVENT", "pricingPerEvent": {"actorChargeEvents": {"result": {"eventPriceUsd": 0.5}}}}]
LISTING = {"isPublic": True, "title": "T", "description": "D", "seoTitle": "ST", "seoDescription": "SD",
           "categories": ["TOOLS"], "pricingInfos": PRICED}


PODCAST_ENV = [{"name": "ASSEMBLYAI_API_KEY", "isSecret": True},
               {"name": "STT_ENGINE_ORDER", "value": "assemblyai", "isSecret": False},
               {"name": "OPERATOR_USER_IDS", "value": "u1,u2", "isSecret": False}]


def live_actor(name="sitemap-url-extractor", **over):
    opts = {"memoryMbytes": 1024 if name == "podcast-transcriber" else 256}
    if name in ("broken-link-auditor", "podcast-transcriber"):
        opts["timeoutSecs"] = 7200
    extra = {"versions": [{"versionNumber": "0.1", "envVars": PODCAST_ENV}]} if name == "podcast-transcriber" else {}
    return {"id": "x", "name": name, **LISTING, "defaultRunOptions": opts, **extra, **over}


@pytest.mark.parametrize("name", sorted(LIVE))
def test_live_guard_passes_public_priced_actor(name):
    assert guard.live_problems(live_actor(name), guard.listing_view(live_actor(name)), name) == []


@pytest.mark.parametrize("over", [
    {"isPublic": False},
    {"pricingInfos": []},
    {"pricingInfos": [{"pricingModel": "FREE"}]},
    {"title": "other"}, {"description": "other"}, {"seoTitle": "o"}, {"seoDescription": "o"}, {"categories": ["SEO_TOOLS"]},
    {"actorPricing": {"x": 1}},
    {"defaultRunOptions": {"memoryMbytes": 4096}},
    {"defaultRunOptions": {}},
])
def test_live_guard_fails_on_change(over):
    base = guard.listing_view(live_actor())
    assert guard.live_problems(live_actor(**over), base, "sitemap-url-extractor")


@pytest.mark.parametrize("timeout", [3600, None])
def test_live_guard_requires_7200_for_site_migration_qa_only(timeout):
    opts = {"memoryMbytes": 256, **({"timeoutSecs": timeout} if timeout else {})}
    a = live_actor("broken-link-auditor", defaultRunOptions=opts)
    assert any("timeoutSecs" in p for p in guard.live_problems(a, guard.listing_view(a), "broken-link-auditor"))
    other = live_actor("sitemap-url-extractor", defaultRunOptions=opts)  # any timeout is kept for the others
    assert guard.live_problems(other, guard.listing_view(other), "sitemap-url-extractor") == []


def test_live_guard_main(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("APIFY_TOKEN", "sekret-token")
    monkeypatch.chdir(tmp_path)
    bl = tmp_path / "bl.json"
    bl.write_text(json.dumps({"sitemap-url-extractor": guard.listing_view(live_actor())}))
    assert guard.main(["--live", "--baseline", str(bl), "sitemap-url-extractor"], fetch_fn=lambda n, t: live_actor()) == 0
    assert (tmp_path / "dom-to-gavriel-line.md").read_text().count("rebuilt LIVE") == 1
    assert guard.main(["--live", "--baseline", str(bl), "sitemap-url-extractor"],
                      fetch_fn=lambda n, t: live_actor(isPublic=False)) == 1
    assert "sekret-token" not in capsys.readouterr().err
    # not on the live list, or no baseline: fail closed
    assert guard.main(["--live", "--baseline", str(bl), "wayback-domain-history"], fetch_fn=lambda n, t: {}) == 2
    assert guard.main(["--live", "sitemap-url-extractor"], fetch_fn=lambda n, t: live_actor()) == 2
    assert guard.main(["--live", "--baseline", str(bl), "broken-link-auditor"], fetch_fn=lambda n, t: live_actor()) == 2


def test_baseline_records_listing_and_rejects_private(monkeypatch, tmp_path):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    out = tmp_path / "b.json"
    assert baseline.main([str(out), "sitemap-url-extractor"], fetch_fn=lambda n, t: live_actor()) == 0
    assert json.loads(out.read_text())["sitemap-url-extractor"] == guard.listing_view(live_actor())
    assert baseline.main([str(out), "sitemap-url-extractor"], fetch_fn=lambda n, t: live_actor(isPublic=False)) == 1
    assert baseline.main([str(out), "wayback-domain-history"], fetch_fn=lambda n, t: {}) == 2


# ---- change detection (merge to main)
def test_select_only_changed_live_actor():
    assert changed.select(["apify-actors/sitemap-url-extractor/src/core.py", "README.md"]) == ["sitemap-url-extractor"]


def test_select_private_or_other_changes_select_nothing():
    assert changed.select(["apify-actors/wayback-domain-history/src/core.py", "apify-actors/ai-brand-mention-check/x.py"]) == []
    assert changed.select([".github/workflows/apify-push.yml", "apify-actors/tools/apify_guard.py", "src/app.ts"]) == []
    assert changed.select(["apify-actors/sitemap-url-extractor-evil/x.py"]) == []


def test_select_several_in_allow_list_order():
    files = ["apify-actors/broken-link-auditor/a", "apify-actors/bulk-domain-availability-checker/b", "apify-actors/wayback-domain-history/c"]
    assert changed.select(files) == ["bulk-domain-availability-checker", "broken-link-auditor"]


def test_changed_files_from_a_real_fake_main(tmp_path):
    import subprocess

    def git(*a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=tmp_path, check=True,
                              capture_output=True, text=True).stdout.strip()

    git("init", "-q")
    for d in ("sitemap-url-extractor", "wayback-domain-history"):
        (tmp_path / "apify-actors" / d).mkdir(parents=True)
        (tmp_path / "apify-actors" / d / "f.py").write_text("1")
    git("add", "."), git("commit", "-qm", "base")
    base = git("rev-parse", "HEAD")
    (tmp_path / "apify-actors" / "sitemap-url-extractor" / "f.py").write_text("2")
    git("commit", "-qam", "live only")
    live = git("rev-parse", "HEAD")
    (tmp_path / "apify-actors" / "wayback-domain-history" / "f.py").write_text("2")
    git("commit", "-qam", "private only")
    head = git("rev-parse", "HEAD")
    cwd = Path.cwd()
    import os
    os.chdir(tmp_path)
    try:
        assert changed.select(changed.changed_files(base, live)) == ["sitemap-url-extractor"]
        assert changed.select(changed.changed_files(live, head)) == []
        assert changed.select(changed.changed_files(changed.ZERO, live)) == ["sitemap-url-extractor"]  # new-branch fallback
        # a replaced queued run: before..after sees only the private change, the built tag still sees the live one
        git("tag", "apify-live-built", base)
        assert changed.select(changed.changed_files(live, head)) == []
        assert changed.select(changed.changed_files(live, head, "apify-live-built")) == ["sitemap-url-extractor"]
        assert changed.select(changed.changed_files(live, head, "no-such-ref")) == []  # missing ref: before..after
        git("tag", "apify-live-built", head, "-f")
        assert changed.select(changed.changed_files(base, head, "apify-live-built")) == []  # nothing new since the last build
        git("checkout", "-q", "-b", "other", base)
        (tmp_path / "x.txt").write_text("x")
        git("add", "."), git("commit", "-qm", "unrelated")
        assert changed.usable_base("apify-live-built", "other") is None  # not an ancestor: fall back
    finally:
        os.chdir(cwd)


# ---- push workflow (static)
def read_workflow(name):
    p = ROOT.parent / ".github" / "workflows" / name
    assert p.is_file(), f"workflow {name} not found in .github/workflows"
    return p.read_text()


WF = read_workflow("apify-push.yml")


def test_push_workflow_triggers_manual_and_main_merge_only():
    on_block = WF.split("\non:")[1].split("\npermissions:")[0]
    assert "schedule" not in WF and "pull_request" not in WF
    assert "workflow_dispatch" in WF
    assert re.search(r"^ +push *:", on_block, re.M)
    assert "branches: [main]" in on_block
    for n in LIVE - MANUAL_ONLY:
        assert f"'apify-actors/{n}/**'" in on_block
    assert not any(f"'apify-actors/{n}/**'" in on_block for n in PRIVATE | MANUAL_ONLY)


def _options(text):
    return set(re.findall(r"^\s+- ([\w-]+)\s*$", text.split("options:")[1].split("permissions:")[0], re.M))


def test_push_workflow_allow_list_exactly_live_and_private_actors():
    assert _options(WF) == LIVE | PRIVATE | {"all-new"}


def test_ci_workflow_selects_changed_live_actors_and_fails_closed():
    wf = WF
    assert "apify_changed.py" in wf and "actor not allowed" in wf
    assert wf.index("python -m pytest") < wf.index("apify_push_source.py")  # pytest before any push
    assert wf.index("apify_baseline.py") < wf.index("apify_push_source.py")  # live baseline before the push
    assert "apify_env_fill.py" not in wf  # must not bake live values into uploaded source
    assert "apify push" not in wf  # CLI would replace env vars / require a CLI secret
    assert "--live" in wf and "secrets.APIFY_TOKEN" in wf
    assert "apify-live-built" in wf and "contents: write" in wf  # diff base = last green build, moved only after a green push
    assert wf.index("apify_guard.py") < wf.rindex("apify-live-built")


def test_push_workflow_never_publishes_or_prices():
    assert not re.search(r"isPublic|categories|pricing|--publish|apify (call|publish)", WF, re.I)
    assert "echo $APIFY_TOKEN" not in WF and "set -x" not in WF


def test_usage_workflow_shape():
    wf = read_workflow("apify-usage.yml")
    assert "cron: '0 6 * * *'" in wf and "workflow_dispatch" in wf and "apify-usage" in wf


# ---- usage job (recorded fixtures, no network)
def fake_api(acts, *, fail=None, runs_total=None):
    """acts: {id: {actor, runs, reviews, issues}}; fail: (path-substring, status)."""
    calls = []

    def http(path, token):
        calls.append(path)
        if fail and fail[0] in path:
            return fail[1], {"error": {}}
        if path == "/v2/users/me":
            return 200, {"data": {"id": "U1", "username": "me", "plan": {"id": "FREE"}, "email": "x@y"}}
        if path.startswith("/v2/users/me/usage"):
            return 200, {"data": {"totalUsageCreditsUsdAfterVolumeDiscount": 1.5}}
        if path.startswith("/v2/acts?my=1"):
            return 200, {"data": {"total": len(acts), "items": [{"id": i} for i in acts]}}
        m = re.match(r"/v2/acts/(\w+)(?:/(\w+))?", path)
        aid, kind = m.group(1), m.group(2)
        limit = (re.search(r"limit=(\d+)", path) or [None, None])[1]
        off = (re.search(r"offset=(\d+)", path) or [None, None])[1]
        a = acts[aid]
        if kind is None:
            return 200, {"data": a["actor"]}
        rows = a[kind]
        o, l = int(off or 0), int(limit or 1000)
        return 200, {"data": {"total": len(rows), "items": rows[o:o + l]}}

    return http, calls


def actor(aid, total_runs=0, users=1, infos=()):
    return {"id": aid, "name": f"n-{aid}", "isPublic": True,
            "stats": {"totalRuns": total_runs, "totalUsers": users}, "pricingInfos": list(infos)}


def test_pagination_collects_all_runs(monkeypatch):
    monkeypatch.setattr(usage, "PAGE", 2)
    runs = [{"status": "SUCCEEDED", "startedAt": f"2026-11-0{i}T00:00:00Z"} for i in range(1, 6)]
    http, calls = fake_api({"A": {"actor": actor("A", 7), "runs": runs, "reviews": [], "issues": []}})
    rep = usage.collect("t", NOW, http=http)
    a = rep["actors"][0]
    assert a["runs"]["ours"] == 5 and a["runs"]["others_all_time"] == 2
    assert sum("/runs" in c for c in calls) == 3  # 2 + 2 + 1


def test_actor_with_zero_runs():
    http, _ = fake_api({"A": {"actor": actor("A"), "runs": [], "reviews": [], "issues": []}})
    a = usage.collect("t", NOW, http=http)["actors"][0]
    assert a["runs"] == {"total": 0, "ours": 0, "others_all_time": 0, "ours_by_status": {}, "ours_by_origin": {},
                         "origin_field_seen": False, "last_started_at": None}


def test_usage_records_the_latest_build_number_or_null():
    """CR-live-manifest-and-drift-check: `build` comes from the same actor read (no extra call); null when Apify has none."""
    built = {**actor("A"), "taggedBuilds": {"latest": {"buildId": "b1", "buildNumber": "0.1.6", "finishedAt": "x"}}}
    http, calls = fake_api({"A": {"actor": built, "runs": [], "reviews": [], "issues": []},
                            "B": {"actor": actor("B"), "runs": [], "reviews": [], "issues": []}})
    by = {a["id"]: a for a in usage.collect("t", NOW, http=http)["actors"]}
    assert by["A"]["build"] == "0.1.6" and by["B"]["build"] is None
    assert not any("/builds" in c for c in calls)


@pytest.mark.parametrize("status", [401, 429])
def test_failure_writes_no_file(tmp_path, status):
    http, _ = fake_api({"A": {"actor": actor("A"), "runs": [], "reviews": [], "issues": []}}, fail=("/reviews", status))
    sleeps = []
    with pytest.raises(usage.UsageError):
        usage.run("t", tmp_path / "usage", tmp_path / "usage", NOW, http=http, sleep=sleeps.append)
    assert not (tmp_path / "usage").exists()
    assert (len(sleeps) == usage.RETRIES - 1) if status == 429 else sleeps == []  # backoff only on 429


@pytest.mark.parametrize("sub", ["/reviews", "/runs", "/v2/acts/A"])
def test_404_on_per_actor_call_is_soft(tmp_path, sub):
    acts = {"A": {"actor": actor("A", 3), "runs": [], "reviews": [], "issues": []},
            "B": {"actor": actor("B", 1), "runs": [], "reviews": [], "issues": []}}
    http0, _ = fake_api(acts)

    def http(path, token):
        if path.startswith("/v2/acts/A") and (path == sub or (sub != "/v2/acts/A" and sub in path)):
            return 404, {"error": {}}
        return http0(path, token)

    p = usage.run("t", tmp_path, tmp_path, NOW, http=http, sleep=lambda s: None)
    rep = json.loads(p.read_text())
    a, b = rep["actors"]
    assert a["id"] == "A" and b["runs"]["total"] == 1  # other actor unaffected
    if sub == "/reviews":
        assert a["reviews"]["total"] is None and a["runs"]["total"] == 3
    elif sub == "/runs":
        assert a["runs"]["ours"] is None and a["runs"]["others_all_time"] is None
    else:
        assert a["runs"]["total"] is None and a["name"] is None
    assert rep["deltas"]["A"]["new_reviews"] is None or sub != "/reviews"


def test_404_on_users_me_fails_job(tmp_path):
    http0, _ = fake_api({"A": {"actor": actor("A"), "runs": [], "reviews": [], "issues": []}})

    def http(path, token):
        return (404, {"error": {}}) if path == "/v2/users/me" else http0(path, token)

    with pytest.raises(usage.UsageError, match="404"):
        usage.run("t", tmp_path / "usage", tmp_path / "usage", NOW, http=http)
    assert not (tmp_path / "usage").exists()


def test_earnings_note_and_no_email(tmp_path):
    http, _ = fake_api({"A": {"actor": actor("A"), "runs": [], "reviews": [], "issues": []}})
    p = usage.run("t", tmp_path, tmp_path, NOW, http=http)
    rep = json.loads(p.read_text())
    assert "not available" in rep["earnings_note"] and rep["actors"][0]["earnings"] == "unavailable"
    assert "x@y" not in p.read_text() and p.name == "2026-11-27.json"


def test_prices_current_vs_pending_tiers():
    infos = [
        {"startedAt": "2026-01-01T00:00:00Z", "pricingModel": "PAY_PER_EVENT",
         "pricingPerEvent": {"actorChargeEvents": {"result": {"eventPriceUsd": 0.5}}}},
        {"startedAt": "2026-11-20T00:00:00Z", "pricingModel": "PAY_PER_EVENT",
         "pricingPerEvent": {"actorChargeEvents": {"result": {"eventTieredPricingUsd": {
             "FREE": {"tieredEventPriceUsd": 0.4}, "GOLD": {"tieredEventPriceUsd": 0.2}}}}}},
        {"startedAt": "2026-12-01T00:00:00Z", "pricingModel": "PAY_PER_EVENT",
         "pricingPerEvent": {"actorChargeEvents": {"result": {"eventPriceUsd": 0.1}}}},
    ]
    v = usage.price_view({"pricingInfos": infos}, NOW)
    assert v["current"]["events"] == {"result": {"FREE": 0.4, "GOLD": 0.2}}
    assert len(v["pending"]) == 1 and v["pending"][0]["startedAt"] == "2026-12-01T00:00:00Z"
    assert v["pending"][0]["events"] == {"result": 0.1}


def test_day_over_day_deltas(tmp_path):
    def make(users, runs, reviews):
        return {"a": {"actor": actor("A", runs, users), "runs": [], "reviews": [{}] * reviews, "issues": []}}

    yesterday = datetime(2026, 11, 26, 6, 0, tzinfo=timezone.utc)
    h1, _ = fake_api({"A": make(1, 0, 0)["a"]})
    usage.run("t", tmp_path, tmp_path, yesterday, http=h1)
    h2, _ = fake_api({"A": make(3, 4, 2)["a"]})
    rep = json.loads(usage.run("t", tmp_path, tmp_path, NOW, http=h2).read_text())
    assert rep["deltas"]["A"] == {"new_users": 2, "new_runs_by_others": 4, "new_reviews": 2, "new_issues": 0}


def test_no_hard_coded_prices_in_new_scripts():
    pat = re.compile(r"(?<!\\)\$\s?\d")
    for f in ("apify_usage.py", "apify_guard.py"):
        assert not pat.search((ROOT / "tools" / f).read_text()), f


# ---- memory: guard check
@pytest.mark.parametrize("opts", [{"defaultRunOptions": {"memoryMbytes": 4096}}, {"defaultRunOptions": {}}, {}])
def test_guard_fails_when_memory_not_256(opts):
    assert any("memoryMbytes" in p for p in guard.problems({"isPublic": False, **opts}))


def test_guard_main_fails_on_4096(monkeypatch, capsys):
    monkeypatch.setenv("APIFY_TOKEN", "sekret-token")
    bad = {"id": "x", "name": "n", "isPublic": False, "defaultRunOptions": {"memoryMbytes": 4096}}
    assert guard.main(["wayback-domain-history"], fetch_fn=lambda n, t: bad) == 1
    assert "sekret-token" not in capsys.readouterr().err


# ---- memory: setter with mocked HTTP
def _mock(current):
    calls = []

    def put_fn(path, token, body):
        calls.append((path, body))
        return {"defaultRunOptions": body["defaultRunOptions"]}

    return (lambda n, t: {"id": "ID1", "isPublic": False, "defaultRunOptions": current}), put_fn, calls


def test_memory_put_sends_only_run_options_and_keeps_others(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "sekret-token")
    fetch_fn, put_fn, calls = _mock({"build": "latest", "timeoutSecs": 3600, "memoryMbytes": 4096})
    assert memory.main(["--live", "bulk-pagespeed-checker"], fetch_fn=fetch_fn, put_fn=put_fn) == 0
    assert calls == [("/v2/acts/ID1", {"defaultRunOptions": {"build": "latest", "timeoutSecs": 3600, "memoryMbytes": 256}})]


def test_memory_live_sets_7200_for_site_migration_qa_only(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    fetch_fn, put_fn, calls = _mock({"build": "latest", "timeoutSecs": 3600, "memoryMbytes": 4096})
    assert memory.main(["--live", "broken-link-auditor"], fetch_fn=fetch_fn, put_fn=put_fn) == 0
    assert calls[-1][1] == {"defaultRunOptions": {"build": "latest", "timeoutSecs": 7200, "memoryMbytes": 256}}
    assert memory.main(["--live", "sitemap-url-extractor"], fetch_fn=fetch_fn, put_fn=put_fn) == 0
    assert calls[-1][1] == {"defaultRunOptions": {"build": "latest", "timeoutSecs": 3600, "memoryMbytes": 256}}  # kept


def test_memory_live_fails_if_timeout_not_applied(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    fetch_fn, _, _ = _mock({})
    assert memory.main(["--live", "broken-link-auditor"], fetch_fn=fetch_fn,
                       put_fn=lambda p, t, b: {"defaultRunOptions": {"memoryMbytes": 256, "timeoutSecs": 3600}}) == 1


def test_memory_rejects_wrong_path_and_unknown_actors(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    fetch_fn, put_fn, calls = _mock({})
    assert memory.main(["sitemap-url-extractor"], fetch_fn=fetch_fn, put_fn=put_fn) == 2  # live actor on the private path
    assert memory.main(["--live", "wayback-domain-history"], fetch_fn=fetch_fn, put_fn=put_fn) == 2
    assert memory.main(["--live", "not-an-actor"], fetch_fn=fetch_fn, put_fn=put_fn) == 2
    assert calls == []


def test_memory_requires_token(monkeypatch):
    monkeypatch.delenv("APIFY_TOKEN", raising=False)
    assert memory.main(["wayback-domain-history"]) == 2


def test_memory_failure_exit_1_without_leaking_token(monkeypatch, capsys):
    monkeypatch.setenv("APIFY_TOKEN", "sekret-token")

    def boom(path, token, body):
        raise RuntimeError(f"https://x/?token={token}")

    fetch_fn, _, _ = _mock({})
    assert memory.main(["wayback-domain-history"], fetch_fn=fetch_fn, put_fn=boom) == 1
    out = capsys.readouterr()
    assert "sekret-token" not in out.out + out.err


def test_memory_fails_if_apify_reports_other_value(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    fetch_fn, _, _ = _mock({})
    assert memory.main(["wayback-domain-history"], fetch_fn=fetch_fn,
                       put_fn=lambda p, t, b: {"defaultRunOptions": {"memoryMbytes": 4096}}) == 1


def test_memory_put_body_never_has_forbidden_fields():
    src = (ROOT / "tools" / "apify_memory.py").read_text()
    assert '{"defaultRunOptions": options}' in src
    assert "isPublic" not in src.split('"""', 2)[2]


def test_push_workflow_sets_memory_before_guard():
    wf = WF
    assert "apify_memory.py" in wf and wf.index("apify_memory.py") < wf.index("apify_guard.py")


# ---- domain-checkup-report is LIVE (U2)
def test_select_domain_checkup_report():
    assert changed.select(["apify-actors/domain-checkup-report/src/main.py"]) == ["domain-checkup-report"]


def test_memory_live_domain_checkup_report_sets_memory_only(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    fetch_fn, put_fn, calls = _mock({"build": "latest", "memoryMbytes": 4096})
    assert memory.main(["--live", "domain-checkup-report"], fetch_fn=fetch_fn, put_fn=put_fn) == 0
    body = calls[-1][1]["defaultRunOptions"]
    assert body["memoryMbytes"] == 256 and "timeoutSecs" not in body


def test_live_guard_domain_checkup_report_listing_unchanged_and_changed():
    a = live_actor("domain-checkup-report")
    base = guard.listing_view(a)
    assert guard.live_problems(a, base, "domain-checkup-report") == []
    for field, value in (("title", "x"), ("description", "x"), ("seoTitle", "x"), ("seoDescription", "x"),
                         ("categories", ["OTHER"]), ("pricingInfos", [])):
        assert guard.live_problems(live_actor("domain-checkup-report", **{field: value}), base, "domain-checkup-report")


# ---- bulk-dns-email-auth-checker is LIVE (Dvir's yes, 12 Dec 2026): a merge touching its folder rebuilds it
DNS = "bulk-dns-email-auth-checker"


def test_select_bulk_dns_email_auth_checker():
    assert DNS in guard.LIVE and DNS not in guard.MANUAL_ONLY and DNS not in guard.PRIVATE
    assert changed.select([f"apify-actors/{DNS}/src/main.py"]) == [DNS]
    assert changed.select(["apify-actors/wayback-domain-history/src/core.py"]) == []
    assert changed.select(["apify-actors/rapidapi-bulk-dns-email-auth-checker/src/main.py"]) == []


@pytest.mark.parametrize("actor", ["domain-checkup-report", DNS])
def test_push_workflow_lists_live_actor(actor):
    wf = WF
    on_block = wf.split("\non:")[1].split("\npermissions:")[0]
    assert f"'apify-actors/{actor}/**'" in on_block
    live_case = [ln for ln in wf.splitlines() if 'echo "MODE=live"' in ln and "case" not in ln and ")" in ln]
    assert any(f"|{actor}|" in ln or f"|{actor})" in ln or f"{actor}|" in ln for ln in live_case)
    assert _options(wf) == LIVE | PRIVATE | {"all-new"}
    if actor == DNS:
        assert DNS in wf.split("\non:")[0]  # header comment


def test_guard_bulk_dns_live_path_ok_private_path_rejected(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    a = live_actor(DNS)
    base = guard.listing_view(a)
    assert guard.live_problems(a, base, DNS) == []
    assert guard.live_problems(live_actor(DNS, isPublic=False), base, DNS)
    assert guard.main([DNS], fetch_fn=lambda n, t: {}) == 2


def test_memory_live_bulk_dns_sets_memory_only(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    fetch_fn, put_fn, calls = _mock({"build": "latest", "memoryMbytes": 4096})
    assert memory.main(["--live", DNS], fetch_fn=fetch_fn, put_fn=put_fn) == 0
    body = calls[-1][1]["defaultRunOptions"]
    assert body["memoryMbytes"] == 256 and "timeoutSecs" not in body


# ---- podcast-transcriber is LIVE: public, priced, 1024 MB, 7200 s, three env vars (issue 276)
PODCAST = "podcast-transcriber"


def podcast_problems(actor, base_actor=None):
    return guard.live_problems(actor, guard.listing_view(base_actor or live_actor(PODCAST)), PODCAST)


def test_podcast_transcriber_is_live_not_private():
    assert PODCAST in guard.LIVE and PODCAST not in guard.PRIVATE
    assert guard.problems(live_actor(PODCAST), PODCAST)  # the private check would reject it: public and priced
    assert any("isPublic is true" in p for p in guard.problems(live_actor(PODCAST), PODCAST))
    assert any("pricingInfos is not empty" in p for p in guard.problems(live_actor(PODCAST), PODCAST))


def test_podcast_transcriber_live_check_passes_public_priced_actor():
    assert podcast_problems(live_actor(PODCAST)) == []


@pytest.mark.parametrize("over", [
    {"isPublic": False},
    {"pricingInfos": []},
    {"defaultRunOptions": {"memoryMbytes": 256, "timeoutSecs": 7200}},
    {"defaultRunOptions": {"memoryMbytes": 1024, "timeoutSecs": 3600}},
    {"defaultRunOptions": {"memoryMbytes": 1024}},
])
def test_podcast_transcriber_live_check_fails_on_change(over):
    assert podcast_problems(live_actor(PODCAST, **over))


@pytest.mark.parametrize("gone", ["ASSEMBLYAI_API_KEY", "STT_ENGINE_ORDER", "OPERATOR_USER_IDS"])
def test_podcast_transcriber_missing_env_var_name_fails(gone):
    env = [v for v in PODCAST_ENV if v["name"] != gone]
    found = podcast_problems(live_actor(PODCAST, versions=[{"envVars": env}]))
    assert f"env var {gone} is missing" in found


def test_podcast_transcriber_changed_env_var_fails_without_printing_values():
    env = [dict(v) for v in PODCAST_ENV]
    env[1]["value"] = "groq"
    env[2]["value"] = "u9"
    env[0]["isSecret"] = False
    found = podcast_problems(live_actor(PODCAST, versions=[{"envVars": env}]))
    assert sorted(found) == ["env var ASSEMBLYAI_API_KEY changed", "env var OPERATOR_USER_IDS changed", "env var STT_ENGINE_ORDER changed"]
    assert not any(w in " ".join(found) for w in ("groq", "u9", "assemblyai", "u1"))


def test_env_view_never_holds_a_value():
    view = guard.env_view(live_actor(PODCAST, versions=[{"envVars": PODCAST_ENV + [{"name": "S", "value": "sekret-value", "isSecret": True}]}]))
    assert "sekret-value" not in json.dumps(view) and "assemblyai" not in json.dumps(view) and "u1,u2" not in json.dumps(view)
    assert view["S"] == {"secret": True}


def test_podcast_transcriber_env_required_even_if_baseline_lacks_it():
    bare = live_actor(PODCAST, versions=[{"envVars": []}])
    assert guard.live_problems(bare, guard.listing_view(bare), PODCAST)


def test_podcast_transcriber_baseline_refuses_actor_without_env(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    out = tmp_path / "b.json"
    assert baseline.main([str(out), PODCAST], fetch_fn=lambda n, t: live_actor(PODCAST, versions=[{"envVars": PODCAST_ENV[:2]}])) == 1
    assert "OPERATOR_USER_IDS" in capsys.readouterr().err
    assert baseline.main([str(out), PODCAST], fetch_fn=lambda n, t: live_actor(PODCAST)) == 0
    assert "u1,u2" not in out.read_text()


def test_podcast_transcriber_guard_main_fails_on_missing_env_without_leaking(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("APIFY_TOKEN", "sekret-token")
    monkeypatch.chdir(tmp_path)
    bl = tmp_path / "bl.json"
    bl.write_text(json.dumps({PODCAST: guard.listing_view(live_actor(PODCAST))}))
    assert guard.main(["--live", "--baseline", str(bl), PODCAST], fetch_fn=lambda n, t: live_actor(PODCAST)) == 0
    assert guard.main(["--live", "--baseline", str(bl), PODCAST],
                      fetch_fn=lambda n, t: live_actor(PODCAST, versions=[{"envVars": PODCAST_ENV[:1]}])) == 1
    err = capsys.readouterr().err
    assert "env var OPERATOR_USER_IDS is missing" in err and "sekret-token" not in err


def test_podcast_transcriber_memory_1024_and_7200_live_others_256(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    fetch_fn, put_fn, calls = _mock({"build": "latest", "memoryMbytes": 4096})
    assert memory.main(["--live", PODCAST], fetch_fn=fetch_fn, put_fn=put_fn) == 0
    assert calls[-1][1] == {"defaultRunOptions": {"build": "latest", "memoryMbytes": 1024, "timeoutSecs": 7200}}
    assert memory.main(["--live", "bulk-pagespeed-checker"], fetch_fn=fetch_fn, put_fn=put_fn) == 0
    assert calls[-1][1] == {"defaultRunOptions": {"build": "latest", "memoryMbytes": 256}}
    assert memory.main([PODCAST], fetch_fn=fetch_fn, put_fn=put_fn) == 2  # not on the private list any more
    assert guard.problems({"isPublic": False, "defaultRunOptions": {"memoryMbytes": 1024}}, "wayback-domain-history")


def test_podcast_transcriber_manual_only_in_workflow_and_selector():
    assert changed.select(["apify-actors/podcast-transcriber/src/main.py"]) == []
    wf = WF
    live_case = [ln for ln in wf.splitlines() if 'echo "MODE=live"' in ln and "case" not in ln and ")" in ln]
    assert any("|podcast-transcriber|" in ln or "|podcast-transcriber)" in ln for ln in live_case)
    assert not any("podcast-transcriber" in ln for ln in wf.splitlines() if 'MODE=private' in ln)
    assert "'apify-actors/podcast-transcriber/**'" not in wf.split("\non:")[1].split("\npermissions:")[0]


# ---- wayback-domain-history: timeoutSecs 300 on the private path, memory stays 256
def test_private_timeouts_require_wayback_300():
    assert guard.PRIVATE_TIMEOUTS["wayback-domain-history"] >= 300
    assert guard.PRIVATE_TIMEOUTS == {"wayback-domain-history": 300, **{n: 180 for n in RAPIDAPI}}


def test_wayback_private_push_sets_300_keeps_256(monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    fetch_fn, put_fn, calls = _mock({"build": "latest", "timeoutSecs": 120, "memoryMbytes": 4096})
    assert memory.main(["wayback-domain-history"], fetch_fn=fetch_fn, put_fn=put_fn) == 0
    assert calls[-1][1] == {"defaultRunOptions": {"build": "latest", "timeoutSecs": 300, "memoryMbytes": 256}}
    assert memory.main(["--live", "bulk-pagespeed-checker"], fetch_fn=fetch_fn, put_fn=put_fn) == 0
    assert "timeoutSecs" in calls[-1][1]["defaultRunOptions"]  # kept from the live actor, not forced


def test_wayback_guard_fails_below_300():
    ok = {"isPublic": False, "defaultRunOptions": {"memoryMbytes": 256, "timeoutSecs": 300}}
    assert guard.problems(ok, "wayback-domain-history") == []
    for opts in ({"memoryMbytes": 256, "timeoutSecs": 120}, {"memoryMbytes": 256}, {"memoryMbytes": 1024, "timeoutSecs": 300}):
        assert guard.problems({"isPublic": False, "defaultRunOptions": opts}, "wayback-domain-history")
    assert guard.problems({"isPublic": False, "defaultRunOptions": {"memoryMbytes": 256}}, "ai-brand-mention-check") == []


# ---- apify_env_fill: empty actor.json names get live values in the worktree only (never printed)
def test_env_fill_copies_live_values_for_empty_names(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    actor_dir = tmp_path / "podcast-transcriber" / ".actor"
    actor_dir.mkdir(parents=True)
    (actor_dir / "actor.json").write_text(json.dumps({
        "environmentVariables": {
            "ASSEMBLYAI_API_KEY": "@assemblyaiApiKey",
            "STT_ENGINE_ORDER": "",
            "OPERATOR_USER_IDS": "",
        }
    }))
    def fetch_fn(name, token):
        return live_actor(name)
    assert env_fill.main([PODCAST], fetch_fn=fetch_fn, root=tmp_path) == 0
    env = json.loads((actor_dir / "actor.json").read_text())["environmentVariables"]
    assert env["ASSEMBLYAI_API_KEY"] == "@assemblyaiApiKey"
    assert env["STT_ENGINE_ORDER"] == "assemblyai"
    assert env["OPERATOR_USER_IDS"] == "u1,u2"
    out = capsys.readouterr()
    text = out.out + out.err
    assert "STT_ENGINE_ORDER" in text and "OPERATOR_USER_IDS" in text
    assert "assemblyai" not in text and "u1,u2" not in text


def test_env_fill_fails_if_live_cannot_supply_an_empty_name(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("APIFY_TOKEN", "sekret-token")
    actor_dir = tmp_path / "podcast-transcriber" / ".actor"
    actor_dir.mkdir(parents=True)
    (actor_dir / "actor.json").write_text(json.dumps({
        "environmentVariables": {"STT_ENGINE_ORDER": "", "ASSEMBLYAI_API_KEY": "@assemblyaiApiKey"}
    }))
    def fetch_fn(name, token):
        return live_actor(name, versions=[{"envVars": [PODCAST_ENV[0]]}])  # secret only; STT missing
    assert env_fill.main([PODCAST], fetch_fn=fetch_fn, root=tmp_path) == 1
    err = capsys.readouterr().err
    assert "STT_ENGINE_ORDER" in err and "sekret-token" not in err
    env = json.loads((actor_dir / "actor.json").read_text())["environmentVariables"]
    assert env["STT_ENGINE_ORDER"] == ""  # unchanged when fill fails


def test_env_fill_noop_without_empty_values(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    actor_dir = tmp_path / "broken-link-auditor" / ".actor"
    actor_dir.mkdir(parents=True)
    original = json.dumps({"name": "broken-link-auditor"})
    (actor_dir / "actor.json").write_text(original)
    assert env_fill.main(["broken-link-auditor"], fetch_fn=lambda n, t: live_actor(n), root=tmp_path) == 0
    assert (actor_dir / "actor.json").read_text() == original
    assert "no empty env values to fill" in capsys.readouterr().out


# ---- apify_push_source: uploads worktree files, never sends envVars
def test_push_source_uploads_files_without_env_vars(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("APIFY_TOKEN", "sekret-token")
    actor_dir = tmp_path / PODCAST
    (actor_dir / ".actor").mkdir(parents=True)
    (actor_dir / "src").mkdir()
    (actor_dir / ".actor" / "actor.json").write_text(json.dumps({
        "version": "0.1",
        "environmentVariables": {
            "ASSEMBLYAI_API_KEY": "@assemblyaiApiKey",
            "STT_ENGINE_ORDER": "",
            "OPERATOR_USER_IDS": "",
        },
    }))
    (actor_dir / "src" / "main.py").write_text("print(1)\n")
    calls = []

    def fetch_fn(name, token):
        return {"id": "act1", "name": name, "versions": [{"versionNumber": "0.1"}]}

    def request_fn(method, path, token, body=None, timeout=30, query=None):
        calls.append((method, path, body, query))
        if method == "POST" and path.endswith("/builds"):
            return {"id": "b1", "status": "READY", "buildNumber": "0.1.6"}
        if method == "GET" and path.endswith("/actor-builds/b1"):
            return {"id": "b1", "status": "SUCCEEDED", "buildNumber": "0.1.6"}
        return {"ok": True}

    assert push_source.main([PODCAST], fetch_fn=fetch_fn, request_fn=request_fn, root=tmp_path, sleep_fn=lambda s: None) == 0
    out = capsys.readouterr()
    assert "0.1.6" in out.out and "sekret-token" not in out.out + out.err
    methods = [c[0] for c in calls]
    assert methods == ["GET", "PUT", "POST", "GET"]
    put_body = calls[1][2]
    assert "envVars" not in put_body and put_body["sourceType"] == "SOURCE_FILES"
    assert calls[2][3] == {"version": "0.1", "tag": "latest", "useCache": True}
    assert calls[2][2] is None
    names = {f["name"] for f in put_body["sourceFiles"]}
    assert names == {".actor/actor.json", "src/main.py"}
    actor_src = next(f["content"] for f in put_body["sourceFiles"] if f["name"] == ".actor/actor.json")
    env = json.loads(actor_src)["environmentVariables"]
    assert env["STT_ENGINE_ORDER"] == "" and env["OPERATOR_USER_IDS"] == ""
    assert env["ASSEMBLYAI_API_KEY"] == "@assemblyaiApiKey"


def test_push_source_fails_if_build_fails(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    actor_dir = tmp_path / "broken-link-auditor"
    (actor_dir / ".actor").mkdir(parents=True)
    (actor_dir / ".actor" / "actor.json").write_text(json.dumps({"version": "0.1"}))
    (actor_dir / "x.py").write_text("x\n")

    def request_fn(method, path, token, body=None, timeout=30, query=None):
        if path.endswith("/versions"):
            return {"items": [{"versionNumber": "0.1"}]}
        if method == "POST":
            return {"id": "b2", "status": "READY", "buildNumber": "0.1.11"}
        if method == "GET":
            return {"id": "b2", "status": "FAILED", "buildNumber": "0.1.11"}
        return {}

    assert push_source.main(["broken-link-auditor"], fetch_fn=lambda n, t: {"id": "a2"}, request_fn=request_fn, root=tmp_path, sleep_fn=lambda s: None) == 1
    err = capsys.readouterr().err
    assert "0.1.11 FAILED" in err


def test_push_workflow_pytest_step_installs_every_actor_requirements():
    # Repo-level tests import packages from other actors (yaml from rapidapi-proxy): install them all before pytest.
    step = WF.split("- name: Pytest first")[1].split("\n      - name:")[0]
    loop = "for r in apify-actors/*/requirements.txt; do pip install -r \"$r\"; done"
    assert loop in step
    assert step.index(loop) < step.index("python -m pytest")


# ---- C2 (CR-apify-push-new-version-and-live-mode-fix, Amendment 1): version choice, no envVars, FREE_PLAN_MAX_ROWS block
BRAND = "ai-brand-mention-check"


def _fake_apify(versions):
    calls = []

    def request_fn(method, path, token, body=None, timeout=30, query=None):
        calls.append((method, path, body, query))
        if method == "GET" and path.endswith("/versions"):
            return {"total": len(versions), "items": [{"versionNumber": v, "envVars": [{"name": "OPENAI_API_KEY", "isSecret": True}]} for v in versions]}
        if method == "POST" and path.endswith("/builds"):
            return {"id": "b9", "status": "READY", "buildNumber": "0.2.7"}
        if method == "GET" and path.endswith("/actor-builds/b9"):
            return {"id": "b9", "status": "SUCCEEDED", "buildNumber": "0.2.7"}
        return {}
    return calls, request_fn


def _brand_dir(tmp_path, version="0.3"):
    d = tmp_path / BRAND
    (d / ".actor").mkdir(parents=True)
    (d / ".actor" / "actor.json").write_text(json.dumps({"version": version, "environmentVariables": {"OPENAI_API_KEY": "@openai"}}))
    (d / "main.py").write_text("print(1)\n")
    return d


def _walk_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _walk_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_keys(v)


def test_push_missing_version_goes_into_latest_existing_and_never_sends_env_vars(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("APIFY_TOKEN", "sekret-token")
    _brand_dir(tmp_path)
    calls, request_fn = _fake_apify(["0.1", "0.2", "0.10"])
    assert push_source.main([BRAND], fetch_fn=lambda n, t: {"id": "act9"}, request_fn=request_fn, root=tmp_path, sleep_fn=lambda s: None) == 0
    writes = [c for c in calls if c[0] in ("PUT", "POST") and "/versions" in c[1]]
    assert [(m, p) for m, p, _, _ in writes] == [("PUT", "/v2/acts/act9/versions/0.10")]  # latest existing (numeric order), never a new 0.3
    assert next(c for c in calls if c[1].endswith("/builds"))[3]["version"] == "0.10"
    for _, _, body, _ in calls:
        assert "envVars" not in set(_walk_keys(body or {}))
    out = capsys.readouterr()
    assert "version 0.10" in out.out and "sekret-token" not in out.out + out.err


def test_push_existing_declared_version_path_unchanged(tmp_path, monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    _brand_dir(tmp_path, "0.2")
    calls, request_fn = _fake_apify(["0.1", "0.2", "0.4"])
    assert push_source.main([BRAND], fetch_fn=lambda n, t: {"id": "act9"}, request_fn=request_fn, root=tmp_path, sleep_fn=lambda s: None) == 0
    assert [(c[0], c[1]) for c in calls if "/versions" in c[1] and c[0] != "GET"] == [("PUT", "/v2/acts/act9/versions/0.2")]


def test_push_creates_version_only_when_none_exists(tmp_path, monkeypatch):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    _brand_dir(tmp_path)
    calls, request_fn = _fake_apify([])
    assert push_source.main([BRAND], fetch_fn=lambda n, t: {"id": "act9"}, request_fn=request_fn, root=tmp_path, sleep_fn=lambda s: None) == 0
    created = [c for c in calls if c[0] == "POST" and c[1].endswith("/versions")]
    assert len(created) == 1 and created[0][2]["versionNumber"] == "0.3"
    assert "envVars" not in set(_walk_keys(created[0][2]))
    assert not [c for c in calls if c[0] == "DELETE"]


def test_brand_mention_is_live_and_manual_only():
    assert BRAND in guard.LIVE and BRAND in guard.MANUAL_ONLY and BRAND not in guard.PRIVATE
    assert changed.select([f"apify-actors/{BRAND}/src/main.py"]) == []


def test_brand_mention_live_guard_passes_unchanged_and_fails_on_change():
    base = live_actor(BRAND)
    assert guard.live_problems(base, guard.listing_view(base), BRAND) == []
    for over in ({"isPublic": False}, {"pricingInfos": []}, {"title": "other"}):
        assert guard.live_problems(live_actor(BRAND, **over), guard.listing_view(base), BRAND)


def test_baseline_refuses_push_when_free_plan_max_rows_is_set(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    env = [{"name": "FREE_PLAN_MAX_ROWS", "value": "secret-ish-5", "isSecret": False}]
    out = tmp_path / "b.json"
    assert baseline.main([str(out), BRAND], fetch_fn=lambda n, t: live_actor(BRAND, versions=[{"envVars": env}])) == 1
    err = capsys.readouterr().err
    assert "FREE_PLAN_MAX_ROWS" in err and "secret-ish-5" not in err and not out.exists()
    assert baseline.main([str(out), BRAND], fetch_fn=lambda n, t: live_actor(BRAND)) == 0


# ---- CR-apify-cold-start-pack Part C: bulk-pagespeed-checker is public and priced on the Store, so it is LIVE, manual only
PAGESPEED = "bulk-pagespeed-checker"


def test_pagespeed_is_live_manual_only_not_private():
    assert PAGESPEED in guard.LIVE and PAGESPEED in guard.MANUAL_ONLY and PAGESPEED not in guard.PRIVATE
    assert changed.select([f"apify-actors/{PAGESPEED}/src/main.py"]) == []  # a merge never rebuilds it


def test_pagespeed_workflow_live_manual_only_and_not_in_all_new():
    lines = WF.splitlines()
    live_case = [ln for ln in lines if 'echo "MODE=live"' in ln and "case" not in ln and ")" in ln]
    assert any(f"|{PAGESPEED})" in ln or f"|{PAGESPEED}|" in ln for ln in live_case)
    assert not any(PAGESPEED in ln for ln in lines if "MODE=private" in ln)
    all_new = next(ln for ln in lines if ln.strip().startswith("all-new)"))
    assert PAGESPEED not in all_new and "wayback-domain-history" in all_new
    assert f"'apify-actors/{PAGESPEED}/**'" not in WF.split("\non:")[1].split("\npermissions:")[0]


def test_pagespeed_and_brand_lanes_are_live_in_registry():
    import tomllib
    lanes = {a["name"]: a["lane"] for a in tomllib.loads((ROOT / "actors.toml").read_text())["actor"]}
    assert lanes[PAGESPEED] == "live" and lanes["ai-brand-mention-check"] == "live"
    assert {n for n, lane in lanes.items() if lane == "live"} == set(guard.LIVE)


def test_pagespeed_live_guard_and_baseline(monkeypatch, tmp_path):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    a = live_actor(PAGESPEED)
    assert guard.live_problems(a, guard.listing_view(a), PAGESPEED) == []
    assert guard.live_problems(live_actor(PAGESPEED, isPublic=False), guard.listing_view(a), PAGESPEED)
    assert guard.main([PAGESPEED], fetch_fn=lambda n, t: {}) == 2  # no longer on the private path
    out = tmp_path / "b.json"
    assert baseline.main([str(out), PAGESPEED], fetch_fn=lambda n, t: live_actor(PAGESPEED)) == 0


# ---- CR-apify-push-rapidapi-manual-dispatch (22 Dec 2026): the two RapidAPI backends, manual private push only
def test_rapidapi_manual_private_only_in_workflow():
    lines = WF.splitlines()
    private_case = next(ln for ln in lines if ln.strip().startswith("wayback-domain-history") and "MODE=private" in ln)
    live_case = [ln for ln in lines if 'echo "MODE=live"' in ln and ")" in ln]
    all_new = next(ln for ln in lines if ln.strip().startswith("all-new)"))
    on_block = WF.split("\non:")[1].split("\npermissions:")[0]
    for n in RAPIDAPI:
        assert f"|{n}|" in private_case or f"|{n})" in private_case
        assert not any(n in ln for ln in live_case) and n not in all_new
        assert f"'apify-actors/{n}/**'" not in on_block
        assert n in guard.PRIVATE and n not in guard.LIVE
    assert "rapidapi-sitemap-url-extractor" not in WF


def test_rapidapi_never_selected_by_a_merge():
    files = [f"apify-actors/{n}/src/main.py" for n in RAPIDAPI] + [".github/workflows/apify-push.yml"]
    assert changed.select(files) == []


@pytest.mark.parametrize("name", sorted(RAPIDAPI))
def test_rapidapi_memory_256_timeout_180(monkeypatch, name):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    fetch_fn, put_fn, calls = _mock({"build": "latest", "timeoutSecs": 3600, "memoryMbytes": 4096})
    assert memory.main([name], fetch_fn=fetch_fn, put_fn=put_fn) == 0
    assert calls[-1][1] == {"defaultRunOptions": {"build": "latest", "timeoutSecs": 180, "memoryMbytes": 256}}
    assert memory.main(["--live", name], fetch_fn=fetch_fn, put_fn=put_fn) == 2  # never on the live path


@pytest.mark.parametrize("name", sorted(RAPIDAPI))
def test_rapidapi_guard_private_unpriced_256_180_no_trust_env(name):
    ok = {"isPublic": False, "pricingInfos": [], "defaultRunOptions": {"memoryMbytes": 256, "timeoutSecs": 180},
          "versions": [{"envVars": []}]}
    assert guard.problems(ok, name) == []
    bad = [
        {**ok, "isPublic": True},
        {**ok, "pricingInfos": [{"pricingModel": "PAY_PER_EVENT"}]},
        {**ok, "defaultRunOptions": {"memoryMbytes": 1024, "timeoutSecs": 180}},
        {**ok, "defaultRunOptions": {"memoryMbytes": 256, "timeoutSecs": 300}},
        {**ok, "defaultRunOptions": {"memoryMbytes": 256}},
        {**ok, "versions": [{"envVars": [{"name": "RAPIDAPI_TRUST_INPUT_TIER", "value": "1"}]}]},
    ]
    for actor in bad:
        assert guard.problems(actor, name), actor
    found = guard.problems(bad[-1], name)
    assert found == ["env var RAPIDAPI_TRUST_INPUT_TIER is set"]  # name only, never the value


@pytest.mark.parametrize("name", sorted(RAPIDAPI))
def test_rapidapi_push_sends_no_env_vars(monkeypatch, name):
    monkeypatch.setenv("APIFY_TOKEN", "t")
    calls = []

    def request_fn(method, path, token, body=None, timeout=30, query=None):
        calls.append((method, path, body))
        if path.endswith("/versions") and method == "GET":
            return {"items": [{"versionNumber": "0.1"}]}
        if path.endswith("/builds"):
            return {"id": "b", "status": "SUCCEEDED", "buildNumber": "0.1.9"}
        return {}

    assert push_source.main([name], fetch_fn=lambda n, t: {"id": "x", "name": n}, request_fn=request_fn, sleep_fn=lambda s: None) == 0
    puts = [b for m, p, b in calls if m == "PUT"]
    assert len(puts) == 1 and "envVars" not in puts[0]
    assert all(f["name"].split("/")[0] != "storage" for f in puts[0]["sourceFiles"])
