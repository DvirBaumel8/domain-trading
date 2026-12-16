"""CR-apify-limited-permissions-and-outside-runs (offline, fake data, no network).

A: the five merge-rebuilt live actors keep valid actor.json + schemas, and the push guard fails on any permission level
   other than LIMITED_PERMISSIONS (the level is an actor setting read from the API, not an actor.json key).
C: the usage job splits listed runs into owner and outside by userId, and says "unverified" instead of guessing.
Cold-start pack A.2/A.5: our runs by run origin; an active_30d_outside the owner cannot be ruled out of is "unproven".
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
    assert any(key in p for p in guard.problems(priv, "wayback-domain-history"))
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
    assert o == {"status": "verified", "owner_runs": 2, "outside_runs": 0, "outside_unique_users": 0, "active_30d_outside": 0,
                 "active_30d_outside_upper_bound": 0, "active_30d_outside_proof": "zero"}


def test_distinct_outside_users_counted(monkeypatch):
    monkeypatch.delenv("APIFY_OWNER_USER_ID", raising=False)
    o = outside([run("OWNER", 5), run("u1", 6), run("u1", 7), run("u2", 8)], users_30d=3)
    assert (o["owner_runs"], o["outside_runs"], o["outside_unique_users"], o["active_30d_outside"]) == (1, 3, 2, 2)


def test_owner_idle_for_30_days_count_is_unproven(monkeypatch, capsys):
    """CR-apify-cold-start-pack A.5: the owner did not run it in the window, so the Store's 30-day count may be us."""
    monkeypatch.delenv("APIFY_OWNER_USER_ID", raising=False)
    o = outside([run("OWNER", 60 * 24 * 40)], users_30d=2)
    assert o["active_30d_outside"] == "unproven" and o["active_30d_outside_upper_bound"] == 2
    assert o["active_30d_outside_proof"] == "none" and o["outside_unique_users"] == 0
    assert "UNPROVEN" in capsys.readouterr().err


def test_no_runs_listed_and_store_count_one_is_unproven(monkeypatch):
    monkeypatch.delenv("APIFY_OWNER_USER_ID", raising=False)
    assert outside([], users_30d=1)["active_30d_outside"] == "unproven"


def test_outside_runs_in_window_prove_the_count(monkeypatch):
    monkeypatch.delenv("APIFY_OWNER_USER_ID", raising=False)
    o = outside([run("u1", 5), run("u2", 6), run("OWNER", 60 * 24 * 40)], users_30d=2)
    assert o["active_30d_outside"] == 2 and o["active_30d_outside_proof"] == "outside_runs_in_window"
    o = outside([run("u1", 5), run("OWNER", 60 * 24 * 40)], users_30d=2)  # one proven run, Store says 2: not enough
    assert o["active_30d_outside"] == "unproven"


def test_owner_ran_in_window_is_subtracted_and_proven(monkeypatch):
    monkeypatch.delenv("APIFY_OWNER_USER_ID", raising=False)
    o = outside([run("OWNER", 5)], users_30d=2)
    assert o["active_30d_outside"] == 1 and o["active_30d_outside_proof"] == "owner_subtracted"


def test_zero_store_users_is_zero_not_unproven(monkeypatch):
    monkeypatch.delenv("APIFY_OWNER_USER_ID", raising=False)
    assert outside([], users_30d=0)["active_30d_outside"] == 0


def test_unverified_behaviour_unchanged_by_unproven_rule(monkeypatch):
    monkeypatch.delenv("APIFY_OWNER_USER_ID", raising=False)
    assert outside([run("OWNER", 60 * 24 * 40)], me_id=None, users_30d=2) == {
        "status": "unverified", "owner_runs": None, "outside_runs": None, "outside_unique_users": None, "active_30d_outside": None}


# ---- Part A.2 of CR-apify-cold-start-pack: our runs by Apify run origin (meta.origin)
def _runs_block(runs, **kw):
    return usage.collect("tok", NOW, http=fake(runs, **kw))["actors"][0]["runs"]


def test_our_runs_counted_by_origin(monkeypatch):
    monkeypatch.delenv("APIFY_OWNER_USER_ID", raising=False)
    rs = [dict(run("OWNER", 5), meta={"origin": "WEB"}), dict(run("OWNER", 6), meta={"origin": "API"}),
          dict(run("OWNER", 7), meta={"origin": "WEB"}), run("OWNER", 8)]
    b = _runs_block(rs)
    assert b["ours_by_origin"] == {"WEB": 2, "API": 1, "UNKNOWN": 1} and b["origin_field_seen"] is True


def test_origin_field_missing_is_reported_not_guessed(monkeypatch):
    monkeypatch.delenv("APIFY_OWNER_USER_ID", raising=False)
    b = _runs_block([run("OWNER", 5), dict(run("OWNER", 6), meta=None)])
    assert b["ours_by_origin"] == {"UNKNOWN": 2} and b["origin_field_seen"] is False
    assert _runs_block([])["ours_by_origin"] == {} and _runs_block([])["origin_field_seen"] is False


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
