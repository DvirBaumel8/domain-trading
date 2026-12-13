"""CR-apify-limited-permissions-and-outside-runs (offline, fake data, no network).

A: the five merge-rebuilt live actors keep valid actor.json + schemas, and the push guard fails on any permission level
   other than LIMITED_PERMISSIONS (the level is an actor setting read from the API, not an actor.json key).
C: the usage job splits listed runs into owner and outside by userId, and says "unverified" instead of guessing.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import apify_guard as guard  # noqa: E402
import apify_usage as usage  # noqa: E402

FIVE = ["bulk-dns-email-auth-checker", "bulk-domain-availability-checker", "sitemap-url-extractor",
        "broken-link-auditor", "domain-checkup-report"]
NOW = datetime(2026, 12, 13, 6, 0, tzinfo=timezone.utc)


# ---- Part A
@pytest.mark.parametrize("name", FIVE)
def test_actor_json_and_schemas_parse(name):
    d = ROOT / name / ".actor"
    spec = json.loads((d / "actor.json").read_text())
    assert spec["name"] == name and spec["actorSpecification"] == 1
    for ref in (spec["input"], spec["output"], spec["storages"]["dataset"]):
        assert isinstance(json.loads((d / ref).read_text()), dict)
    assert not {k for k in spec if "permission" in k.lower()}  # set on the actor, checked by the guard after every push


def test_five_are_merge_rebuilt_live_actors():
    assert set(FIVE) == {n for n in guard.LIVE if n not in guard.MANUAL_ONLY}


@pytest.mark.parametrize("key", guard.PERMISSION_KEYS)
@pytest.mark.parametrize("level", ["FULL_PERMISSIONS", None, ""])
def test_guard_fails_unless_limited(key, level):
    priv = {"defaultRunOptions": {"memoryMbytes": 256}, key: level}
    assert any(key in p for p in guard.problems(priv, "bulk-pagespeed-checker"))
    live = {"isPublic": True, "defaultRunOptions": {"memoryMbytes": 256}, key: level}
    assert any(key in p for p in guard.live_problems(live, guard.listing_view(live), "sitemap-url-extractor"))


def test_guard_passes_limited_or_unreported():
    for extra in ({"actorPermissionLevel": "LIMITED_PERMISSIONS"}, {}):
        live = {"isPublic": True, "defaultRunOptions": {"memoryMbytes": 256}, **extra}
        assert guard.live_problems(live, guard.listing_view(live), "domain-checkup-report") == []


# ---- Part C
def run(user, minutes_ago=60):
    ts = datetime.fromtimestamp(NOW.timestamp() - minutes_ago * 60, timezone.utc).isoformat().replace("+00:00", "Z")
    return {"id": f"r-{user}-{minutes_ago}", "userId": user, "status": "SUCCEEDED", "startedAt": ts}


def fake(runs, me_id="OWNER", users_30d=3):
    def http(path, token):
        if path == "/v2/users/me":
            return 200, {"data": {"id": me_id, "username": "me"}}
        if path.startswith("/v2/users/me/usage"):
            return 200, {"data": {}}
        if path.startswith("/v2/acts?my=1"):
            return 200, {"data": {"total": 1, "items": [{"id": "A1"}]}}
        if path.startswith("/v2/acts/A1/runs"):
            return 200, {"data": {"total": len(runs), "items": runs}}
        if path.startswith("/v2/acts/A1/"):
            return 200, {"data": {"total": 0, "items": []}}
        return 200, {"data": {"id": "A1", "name": "a", "stats": {"totalRuns": len(runs), "totalUsers30Days": users_30d}}}
    return http


def outside(runs, **kw):
    return usage.collect("tok", NOW, http=fake(runs, **kw))["actors"][0]["outside"]


def test_owner_runs_only(monkeypatch):
    monkeypatch.delenv("APIFY_OWNER_USER_ID", raising=False)
    o = outside([run("OWNER", 5), run("OWNER", 10)], users_30d=1)
    assert o == {"status": "verified", "owner_runs": 2, "outside_runs": 0, "outside_unique_users": 0, "active_30d_outside": 0}


def test_distinct_outside_users_counted(monkeypatch):
    monkeypatch.delenv("APIFY_OWNER_USER_ID", raising=False)
    o = outside([run("OWNER", 5), run("u1", 6), run("u1", 7), run("u2", 8)], users_30d=3)
    assert (o["owner_runs"], o["outside_runs"], o["outside_unique_users"], o["active_30d_outside"]) == (1, 3, 2, 2)


def test_owner_not_subtracted_when_idle_for_30_days(monkeypatch):
    monkeypatch.delenv("APIFY_OWNER_USER_ID", raising=False)
    assert outside([run("OWNER", 60 * 24 * 40)], users_30d=2)["active_30d_outside"] == 2


def test_env_owner_id_used_when_me_has_none(monkeypatch):
    monkeypatch.setenv("APIFY_OWNER_USER_ID", "OWNER")
    assert outside([run("OWNER"), run("u9")], me_id=None)["outside_unique_users"] == 1


@pytest.mark.parametrize("runs", [[run("OWNER"), run("u1")], []])
def test_unknown_owner_is_unverified(monkeypatch, capsys, runs):
    monkeypatch.delenv("APIFY_OWNER_USER_ID", raising=False)
    o = outside(runs, me_id=None)
    assert o["status"] == "unverified" and o["outside_runs"] is None and o["outside_unique_users"] is None
    err = capsys.readouterr().err
    assert "UNVERIFIED" in err and "tok" not in err


def test_run_without_user_id_is_unverified(monkeypatch):
    monkeypatch.delenv("APIFY_OWNER_USER_ID", raising=False)
    r = run("u1")
    del r["userId"]
    assert outside([run("OWNER"), r])["status"] == "unverified"
