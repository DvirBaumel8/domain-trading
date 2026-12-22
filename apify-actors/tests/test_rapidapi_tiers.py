"""CR-rapidapi-free-tier-caps (12 Dec 2026): vendored copies, tier caps, per-plan breaker, relay. Offline, fake data."""
import asyncio
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shared"))
import rapidapi_caps as caps  # noqa: E402
import rapidapi_cu_breaker as breaker  # noqa: E402
import rapidapi_relay as relay  # noqa: E402

PRIVATE = ["rapidapi-bulk-dns-email-auth-checker", "rapidapi-bulk-domain-availability-checker", "rapidapi-sitemap-url-extractor"]
SITEMAPS = ["sitemap-url-extractor", "rapidapi-sitemap-url-extractor"]
NOW = datetime(2026, 12, 13, 23, 30, tzinfo=timezone.utc)
SECRET = "unit-test-proxy-secret"
ENV = {"RAPIDAPI_PROXY_SECRET": SECRET}


# ---- vendored copies: byte-identity to shared/ is checked once by test_contract.test_vendored_copies_match_shared

def test_sitemap_core_and_fetch_code_identical_in_both_actors():
    a, b = ((ROOT / n / "src" / "core.py").read_bytes() for n in SITEMAPS)
    assert a == b

    def section(n):
        t = (ROOT / n / "src" / "main.py").read_text()
        return t[t.index("async def fetch("):t.index("async def invalid_input_exit(")]
    assert section(SITEMAPS[0]) == section(SITEMAPS[1])


def test_public_actors_never_import_the_breaker_or_tiers():
    for n in ["bulk-dns-email-auth-checker", "bulk-domain-availability-checker", "sitemap-url-extractor"]:
        for p in (ROOT / n / "src").glob("*.py"):
            text = p.read_text()
            assert "rapidapi_caps" not in text and "rapidapi_cu_breaker" not in text and "rapidapiTier" not in text, p


@pytest.mark.parametrize("name", PRIVATE)
def test_no_schema_default_on_tiered_limits(name):
    props = json.loads((ROOT / name / ".actor" / "input_schema.json").read_text())["properties"]
    key = "maxUrlsPerSite" if "sitemap" in name else "maxDomains"
    assert "default" not in props[key], "Apify fills a schema default in, which would break the free cap"
    assert caps.TIER_FIELD not in props


# ---- caps ------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("raw,want", [("PRO", "pro"), (" ultra ", "ultra"), ("Mega", "mega"), ("BASIC", "free"), ("free", "free"),
                                      ("", "free"), (None, "free"), ("enterprise", "free"), (3, "free"), (["pro"], "free")])
def test_tier_of(raw, want):
    assert caps.tier_of(raw) == want


def test_tier_from_input_needs_the_trust_switch():
    # Enforcement off (CR-rapidapi-paid-caps-fix 22 Dec 2026): every caller gets the full paid caps, whatever it sends.
    for env in ({}, None, {"RAPIDAPI_TRUST_INPUT_TIER": "true"}, {"RAPIDAPI_TRUST_INPUT_TIER": "0"}):
        for inp in ({}, None, {"rapidapiTier": "free"}, {"rapidapiTier": "BASIC"}, {"rapidapiTier": "MEGA"}):
            assert caps.tier_from_input(inp, env) == caps.UNTIERED == "pro"
    # Enforcement on: the relay's field decides; missing or unknown is free.
    assert caps.tier_from_input({"rapidapiTier": "MEGA"}, {"RAPIDAPI_TRUST_INPUT_TIER": "1"}) == "mega"
    assert caps.tier_from_input({}, {"RAPIDAPI_TRUST_INPUT_TIER": "1"}) == "free"
    assert caps.tier_from_input({"rapidapiTier": "BASIC"}, {"RAPIDAPI_TRUST_INPUT_TIER": "1"}) == "free"


def test_no_tier_env_keeps_full_paid_caps():
    tier = caps.tier_from_input({}, {})
    caps.enforce_availability({}, 150, tier)
    caps.enforce_dns({}, 100, tier)
    caps.enforce_sitemap({"maxUrlsPerSite": 400}, 3, tier)
    assert caps.enforce_availability_input({}, tier) == 150 and caps.sitemap_url_cap({}, tier) == 400
    for call in (lambda: caps.enforce_availability({}, 151, tier), lambda: caps.enforce_dns({}, 101, tier)):
        with pytest.raises(caps.CapError):
            call()


@pytest.mark.parametrize("tier", ["free", "unknown"])
def test_free_caps(tier):
    caps.enforce_dns({}, 10, tier)
    caps.enforce_availability({}, 10, tier)
    caps.enforce_sitemap({}, 1, tier)
    assert caps.sitemap_url_cap({}, tier) == caps.sitemap_url_cap({"checkStatus": True}, tier) == 10
    for call in (lambda: caps.enforce_dns({}, 11, tier), lambda: caps.enforce_availability({}, 11, tier),
                 lambda: caps.enforce_sitemap({}, 2, tier), lambda: caps.enforce_sitemap({"maxUrlsPerSite": 11}, 1, tier),
                 lambda: caps.enforce_dns({"maxDomains": 100}, 1, tier)):
        with pytest.raises(caps.CapError):
            call()


@pytest.mark.parametrize("tier", ["pro", "ultra", "mega"])
def test_paid_caps_keep_full_limits(tier):
    caps.enforce_dns({}, 100, tier)
    caps.enforce_availability({}, 150, tier)
    caps.enforce_sitemap({"maxUrlsPerSite": 400}, 3, tier)
    assert caps.sitemap_url_cap({"checkStatus": True}, tier) == 80
    for call in (lambda: caps.enforce_dns({}, 101, tier), lambda: caps.enforce_availability({}, 151, tier),
                 lambda: caps.enforce_sitemap({}, 4, tier), lambda: caps.enforce_sitemap({"maxUrlsPerSite": 401}, 1, tier)):
        with pytest.raises(caps.CapError):
            call()


def test_default_tier_is_free():
    with pytest.raises(caps.CapError):
        caps.enforce_dns({}, 11)


# ---- breaker ---------------------------------------------------------------------------------------------------------

class Store:
    def __init__(self):
        self.rec, self.writes = None, 0

    async def get_value(self, key):
        assert key == breaker.RECORD_KEY
        return self.rec

    async def set_value(self, key, value):
        self.rec, self.writes = json.loads(json.dumps(value)), self.writes + 1


ON = {"RAPIDAPI_CU_BREAKER_ENABLED": "1", "RAPIDAPI_FREE_DAILY_CU_LIMIT": "1.0", "RAPIDAPI_PAID_DAILY_CU_LIMIT": "5"}


def run(coro):
    return asyncio.run(coro)


def test_breaker_off_by_default_touches_nothing():
    s = Store()
    assert run(breaker.gate(s, "free", {}, NOW)) == (False, False)
    assert run(breaker.record(s, "free", 99, {}, NOW)) == 0.0
    assert s.writes == 0 and not breaker.enabled({}) and not breaker.enabled({"RAPIDAPI_CU_BREAKER_ENABLED": "0"})


def test_free_trip_blocks_free_only_and_alerts_once():
    s = Store()
    run(breaker.record(s, "free", 0.6, ON, NOW))
    assert run(breaker.gate(s, "free", ON, NOW)) == (False, False)
    run(breaker.record(s, "free", 0.4, ON, NOW))
    assert run(breaker.gate(s, "free", ON, NOW)) == (True, True)
    assert run(breaker.gate(s, None, ON, NOW)) == (True, False), "missing tier counts as free; the alert is not repeated"
    for t in ("pro", "ULTRA", "mega"):
        assert run(breaker.gate(s, t, ON, NOW)) == (False, False)


def test_paid_trip_does_not_block_free():
    s = Store()
    run(breaker.record(s, "mega", 5, ON, NOW))
    assert run(breaker.gate(s, "pro", ON, NOW))[0] is True
    assert run(breaker.gate(s, "free", ON, NOW))[0] is False


def test_counters_reset_on_utc_day_rollover():
    s = Store()
    run(breaker.record(s, "free", 2, ON, NOW))
    assert run(breaker.gate(s, "free", ON, NOW))[0]
    tomorrow = NOW + timedelta(hours=1)  # 00:30 UTC next day (02:30 in Israel is the same rule)
    assert run(breaker.gate(s, "free", ON, tomorrow)) == (False, False)
    run(breaker.record(s, "free", 0.1, ON, tomorrow))
    assert list(s.rec["used"]) == [breaker.day_key(tomorrow, "free")], "older days are dropped"


def test_limits_from_env_and_bad_values():
    assert breaker.limit_for("free", {}) == 1.0 and breaker.limit_for("paid", {}) == 20.0
    assert breaker.limit_for("free", {"RAPIDAPI_FREE_DAILY_CU_LIMIT": "x"}) == 1.0
    assert breaker.limit_for("paid", {"RAPIDAPI_PAID_DAILY_CU_LIMIT": "-3"}) == 20.0
    assert breaker.estimate_cu(3600, 1024) == 1.0 and breaker.estimate_cu(-5) == 0.0


# ---- relay -----------------------------------------------------------------------------------------------------------

class Upstream:
    def __init__(self, result=None, exc=None):
        self.calls, self.result, self.exc = [], result, exc

    async def __call__(self, tool, inp):
        self.calls.append((tool, inp))
        if self.exc:
            raise self.exc
        return self.result if self.result is not None else (201, [{"domain": "a.example"}], 12.0)


def call(tool="rapidapi-bulk-dns-email-auth-checker", headers=None, body=None, env=None, upstream=None, store=None):
    up = upstream or Upstream()
    hdr = {"X-RapidAPI-Proxy-Secret": SECRET} if headers is None else headers
    raw = body if isinstance(body, bytes) else json.dumps(body if body is not None else {"domains": ["a.example"]}).encode()
    status, payload = run(relay.handle(tool, hdr, raw, ENV if env is None else env, upstream=up, store=store or Store(), now=NOW))
    return status, payload, up


@pytest.mark.parametrize("headers", [{}, {"X-RapidAPI-Proxy-Secret": "wrong"}, {"X-RapidAPI-Proxy-Secret": ""},
                                     {"X-RapidAPI-Subscription": "MEGA"}, {"X-RapidAPI-Proxy-Secret": SECRET + "x"}])
def test_missing_or_wrong_secret_is_403_and_nothing_runs(headers):
    status, payload, up = call(headers=headers, body={"domains": ["a.example"] * 50})
    assert status == 403 and payload["error"]["code"] == "forbidden" and up.calls == []


def test_no_secret_configured_rejects_everything():
    status, _, up = call(env={})
    assert status == 403 and up.calls == []


def test_secret_compare_is_constant_time():
    assert "hmac.compare_digest" in (ROOT / "shared" / "rapidapi_relay.py").read_text()


def test_forged_mega_tier_without_secret_rejected_and_with_secret_unlocks():
    doms = [f"d{i}.example" for i in range(50)]
    assert call(headers={"X-RapidAPI-Subscription": "MEGA"}, body={"domains": doms})[0] == 403
    status, payload, up = call(headers={"X-RapidAPI-Proxy-Secret": SECRET, "X-RapidAPI-Subscription": "MEGA"},
                               body={"domains": doms, "rapidapiTier": "pro"})
    assert status == 200 and up.calls[0][1]["rapidapiTier"] == "mega"


def test_client_tier_field_is_overwritten_with_the_verified_tier():
    status, _, up = call(body={"domains": ["a.example"], "rapidapiTier": "mega"})
    assert status == 200 and up.calls[0][1]["rapidapiTier"] == "free"


@pytest.mark.parametrize("tool,key,ok,over", [
    ("rapidapi-bulk-dns-email-auth-checker", "domains", 10, 11),
    ("rapidapi-bulk-domain-availability-checker", "domains", 10, 11),
    ("rapidapi-sitemap-url-extractor", "startUrls", 1, 2)])
def test_free_caps_fail_fast_before_upstream(tool, key, ok, over):
    items = [f"https://s{i}.example/sitemap.xml" if "sitemap" in tool else f"d{i}.example" for i in range(over)]
    assert call(tool, body={key: items[:ok]})[0] == 200
    status, payload, up = call(tool, body={key: items})
    assert status == 400 and payload["error"]["code"] == "over_cap" and up.calls == []
    paid = {"X-RapidAPI-Proxy-Secret": SECRET, "X-RapidAPI-Subscription": "PRO"}
    assert call(tool, headers=paid, body={key: items})[0] == 200


def test_sitemap_free_max_urls():
    status, payload, _ = call("rapidapi-sitemap-url-extractor", body={"startUrls": ["https://a.example"], "maxUrlsPerSite": 400})
    assert status == 400 and "maxUrlsPerSite" in payload["error"]["message"]


@pytest.mark.parametrize("result,exc,want", [
    ((400, {"error": {"type": "run-failed", "message": "Actor run did not succeed (run ID: abc, status: FAILED)"}}, 1), None, 502),
    ((400, {"error": {"message": "Field input.domains is required"}}, 1), None, 502),
    ((408, {"error": {"message": "Actor run timed out (actor mKqSGmlx8krmtqgpU)"}}, 300), None, 504),
    ((201, {"not": "a list"}, 1), None, 502),
    (None, RuntimeError("Traceback ... Actor run did not succeed ... actorId=abc"), 502)])
def test_upstream_errors_are_masked(result, exc, want):
    status, payload, _ = call(upstream=Upstream(result=result, exc=exc))
    text = json.dumps(payload)
    assert status == want and set(payload["error"]) == {"code", "message", "details"}
    assert not re.search(r"Actor run|did not succeed|input\.domains|Traceback|actor|abc", text, re.I)


def test_bad_body():
    assert call(body=b"{not json")[0] == 400
    assert call(body=b"[1, 2]")[0] == 400
    assert call(body=b" " * (256 * 1024 + 1))[0] == 413
    assert call(tool="nope")[0] == 404


def test_relay_breaker_free_429_paid_continues():
    store = Store()
    env = dict(ENV, **ON)
    run(breaker.record(store, "free", 1.0, env, NOW))
    status, payload, up = call(env=env, store=store)
    assert status == 429 and payload["error"]["message"] == "Daily capacity reached for this plan" and up.calls == []
    paid = {"X-RapidAPI-Proxy-Secret": SECRET, "X-RapidAPI-Subscription": "ULTRA"}
    status, _, up = call(headers=paid, env=env, store=store)
    assert status == 200 and len(up.calls) == 1
    assert store.rec["used"][breaker.day_key(NOW, "paid")] == pytest.approx(breaker.estimate_cu(12.0))


def test_relay_is_stdlib_only():
    text = (ROOT / "shared" / "rapidapi_relay.py").read_text()
    imports = set(re.findall(r"^(?:import|from) (\w+)", text, re.M))
    assert imports <= {"__future__", "asyncio", "hmac", "json", "rapidapi_caps", "rapidapi_cu_breaker"}, imports
