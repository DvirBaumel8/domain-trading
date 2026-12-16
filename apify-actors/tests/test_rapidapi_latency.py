"""Offline latency benchmark for the RapidAPI availability and DNS/email-auth APIs (CR-rapidapi-latency-and-docs-2026-12-14).

Fake slow upstreams (DoH, RDAP, IANA files) with seeded latency, hangs and 429/503 answers; no socket is opened.
Every fake latency and every deadline (rapidapi_fast.Timing) is multiplied by K, so the benchmark runs in about a
second; reported times are divided by K back to modelled seconds. A hang honours the request's httpx read timeout
the way a real socket does (ReadTimeout after it), so the old resolver is modelled fairly too.
Targets: p95 at most 5 s for 1 item and 15 s for 10 items; every item comes back as a JSON row; nothing raises.
"""
import asyncio
import importlib
import importlib.util
import json
import random
import socket
import sys
import time
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]
K = 0.02  # time scale: 1 modelled second = 20 ms
TRIALS = 30
P95_1, P95_10 = 5.0, 15.0


def load(pkg: str, actor: str):
    """Import <actor>/src as package `pkg` (both actors name their package `src`)."""
    if pkg not in sys.modules:
        spec = importlib.util.spec_from_file_location(pkg, ROOT / actor / "src" / "__init__.py",
                                                      submodule_search_locations=[str(ROOT / actor / "src")])
        mod = importlib.util.module_from_spec(spec)
        sys.modules[pkg] = mod
        spec.loader.exec_module(mod)
    return importlib.import_module(f"{pkg}.main"), importlib.import_module(f"{pkg}.rapidapi_fast")


AV, AV_FAST = load("rapidapi_avail_src", "rapidapi-bulk-domain-availability-checker")
DNS, DNS_FAST = load("rapidapi_dns_src", "rapidapi-bulk-dns-email-auth-checker")
REAL_CLIENT = httpx.AsyncClient


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network used in the offline benchmark")
    monkeypatch.setattr(socket.socket, "connect", boom)
    AV_FAST.CACHE.clear()
    DNS_FAST.CACHE.clear()
    yield
    AV_FAST.CACHE.clear()
    DNS_FAST.CACHE.clear()


# ---- fake upstreams ------------------------------------------------------------------------------------------------

class Upstreams:
    """Seeded fake DoH, RDAP and IANA servers. Latencies in modelled seconds; `bad` raises the failure rates."""

    def __init__(self, seed: int, bad: float = 1.0, registered=()):
        self.rng = random.Random(seed)
        self.bad = bad
        self.registered = set(registered)
        self.requests = 0

    def pick(self, table):
        x, acc = self.rng.random(), 0.0
        for p, what in table:
            acc += p * (self.bad if what != "ok" else 1)
            if x < acc:
                return what
        return "ok"

    async def wait(self, req: httpx.Request, seconds: float):
        read = (req.extensions.get("timeout") or {}).get("read")
        if read is not None and seconds * K > read:
            await asyncio.sleep(read)
            raise httpx.ReadTimeout("fake read timeout", request=req)
        await asyncio.sleep(seconds * K)

    async def __call__(self, req: httpx.Request) -> httpx.Response:
        self.requests += 1
        url = str(req.url)
        if "data.iana.org/rdap/dns.json" in url:
            fate = self.pick([(0.10, "hang")])
            await self.wait(req, 40 if fate == "hang" else self.rng.uniform(0.2, 1.2))
            return httpx.Response(200, json={"services": [[["com", "net"], ["https://rdap.fake/v1/"]],
                                                          [["org"], ["https://rdap.fake-org/"]]]})
        if "tlds-alpha-by-domain" in url:
            await self.wait(req, self.rng.uniform(0.2, 1.0))
            return httpx.Response(503)
        if "dns-query" in url or "dns.google" in url:
            fate = self.pick([(0.04, "hang"), (0.07, "slow"), (0.04, "503")])
            await self.wait(req, 30 if fate == "hang" else self.rng.uniform(0.8, 1.4) if fate == "slow" else self.rng.uniform(0.02, 0.35))
            if fate == "503":
                return httpx.Response(503)
            return httpx.Response(200, json=self.dns_answer(req.url.params["name"], req.url.params["type"]))
        if url.startswith("https://rdap.fake"):
            fate = self.pick([(0.07, "hang"), (0.10, "slow"), (0.08, "429")])
            await self.wait(req, 60 if fate == "hang" else self.rng.uniform(1.5, 3.0) if fate == "slow" else self.rng.uniform(0.15, 1.0))
            if fate == "429":
                return httpx.Response(429)
            name = url.rsplit("/", 1)[-1]
            if name in self.registered:
                return httpx.Response(200, json={"events": [{"eventAction": "registration", "eventDate": "2001-02-03T00:00:00Z"}],
                                                 "status": ["active"]})
            return httpx.Response(404)
        return httpx.Response(404)

    def dns_answer(self, name: str, rtype: str) -> dict:
        apex = name.split("._domainkey.")[-1].removeprefix("_dmarc.").removeprefix("_mta-sts.").removeprefix("default._bimi.")
        if apex not in self.registered:
            return {"Status": 3}
        data = {"NS": "ns1.host.example.", "MX": "10 mx.host.example.", "A": "192.0.2.1", "AAAA": "2001:db8::1",
                "CAA": '0 issue "letsencrypt.org"'}
        if rtype == "TXT":
            if name.startswith("_dmarc."):
                txt = '"v=DMARC1; p=reject; rua=mailto:d@example.com"'
            elif name.startswith("google._domainkey."):
                txt = '"v=DKIM1; k=rsa; p=MIGfMA0"'
            elif name == apex:
                txt = '"v=spf1 include:_spf.example.com -all"'
            else:
                return {"Status": 0}
            return {"Status": 0, "Answer": [{"name": name, "type": 16, "TTL": 60, "data": txt}]}
        if name != apex or rtype not in data:
            return {"Status": 0}
        code = {"NS": 2, "MX": 15, "A": 1, "AAAA": 28, "CAA": 257}[rtype]
        return {"Status": 0, "Answer": [{"name": name, "type": code, "TTL": 60, "data": data[rtype]}]}


def names(rng: random.Random, n: int) -> tuple[list[str], set[str]]:
    out = [f"name{rng.randrange(10**9)}.{rng.choice(['com', 'com', 'net', 'org'])}" for _ in range(n)]
    return out, {d for d in out if rng.random() < 0.5}


def p95(xs):
    xs = sorted(xs)
    return xs[max(0, int(round(0.95 * len(xs))) - 1)]


def client(up):
    return REAL_CLIENT(transport=httpx.MockTransport(up), timeout=10)


async def avail_trial(seed: int, n: int, bad: float = 1.0):
    rng = random.Random(seed)
    doms, reg = names(rng, n)
    up = Upstreams(seed, bad, reg)
    AV_FAST.CACHE.clear()
    t = AV_FAST.TIMING.scaled(K)
    async with client(up) as c:
        t0 = time.perf_counter()
        rows = await AV.check_all([(d, None) for d in doms], c, concurrency=20, timing=t,
                                  throttle=AV.HostThrottle(t.throttle))
        return (time.perf_counter() - t0) / K, rows, doms, reg


async def dns_trial(seed: int, n: int, bad: float = 1.0):
    rng = random.Random(seed)
    doms, reg = names(rng, n)
    up = Upstreams(seed, bad, reg)
    DNS_FAST.CACHE.clear()
    sel = ["google", "selector1", "selector2", "default"]
    async with client(up) as c:
        t0 = time.perf_counter()
        rows, done = await DNS.check_all(doms, c, selectors=sel, include_records=True, concurrency=10,
                                         budget=DNS.TIME_BUDGET_SECS * K, timing=DNS_FAST.TIMING.scaled(K))
        return (time.perf_counter() - t0) / K, rows, doms, reg


def bench(trial, n):
    times, all_rows = [], []
    for seed in range(TRIALS):
        secs, rows, doms, reg = asyncio.run(trial(1000 * n + seed, n))
        assert rows is not None, "the whole-call budget ran out"
        assert [r["domain"] for r in rows] == doms  # one row per item, input order
        json.dumps(rows)  # every row is plain JSON
        times.append(secs)
        all_rows += rows
    return p95(times), max(times), all_rows


RESULTS = {}


@pytest.mark.parametrize("n,target", [(1, P95_1), (10, P95_10)])
def test_availability_p95(n, target):
    q95, worst, rows = bench(avail_trial, n)
    RESULTS[("availability", n)] = q95
    print(f"availability {n} item(s): p95 {q95:.2f} s, max {worst:.2f} s")
    assert q95 <= target, f"p95 {q95:.2f} s over {target} s"
    ok = [r for r in rows if r["status"] != "unknown"]
    assert len(ok) / len(rows) >= 0.85, "too many unknown rows under the fake failure rates"
    for r in rows:  # likely_available: the fake bootstrap hung, so DNS-only mode
        assert r["status"] in ("available", "likely_available", "registered", "unknown") and (r["status"] != "unknown" or r["error"])


@pytest.mark.parametrize("n,target", [(1, P95_1), (10, P95_10)])
def test_dns_p95(n, target):
    q95, worst, rows = bench(dns_trial, n)
    RESULTS[("dns", n)] = q95
    print(f"dns {n} item(s): p95 {q95:.2f} s, max {worst:.2f} s")
    assert q95 <= target, f"p95 {q95:.2f} s over {target} s"
    answered = [r for r in rows if r["error"] is None]
    assert len(answered) / len(rows) >= 0.85
    for r in rows:
        assert r["error"] is None or "try this domain again" in r["error"]


def test_dead_upstreams_end_as_error_rows_within_the_deadlines():
    """Every request hangs: rows still come back, bounded by the deadlines, never a raised timeout."""
    async def hang(req):
        await asyncio.sleep(3600 * K)
        return httpx.Response(200)

    async def go():
        t = AV_FAST.TIMING.scaled(K)
        async with REAL_CLIENT(transport=httpx.MockTransport(hang)) as c:
            t0 = time.perf_counter()
            a = await AV.check_all([("dead-one.com", None), ("dead-two.net", None)], c, timing=t, throttle=AV.HostThrottle(t.throttle))
            ta = (time.perf_counter() - t0) / K
            t0 = time.perf_counter()
            d, _ = await DNS.check_all(["dead-one.com"], c, selectors=["google"], include_records=True,
                                       budget=DNS.TIME_BUDGET_SECS * K, timing=DNS_FAST.TIMING.scaled(K))
            return a, ta, d, (time.perf_counter() - t0) / K
    a, ta, d, td = asyncio.run(go())
    assert [r["status"] for r in a] == ["unknown", "unknown"] and all(r["error"] for r in a)
    assert d[0]["error"].startswith("DNS lookup failed") or "timed out" in d[0]["error"]
    assert ta <= P95_1 and td <= P95_1
    json.dumps(a + d)


def test_repeated_names_come_from_the_cache():
    async def go():
        up = Upstreams(7, bad=0, registered={"cached.com"})
        t = AV_FAST.TIMING.scaled(K)
        async with client(up) as c:
            await AV.check_all([("cached.com", None)], c, timing=t, throttle=AV.HostThrottle(0))
            first = up.requests
            rows = await AV.check_all([("cached.com", None)], c, timing=t, throttle=AV.HostThrottle(0))
            return first, up.requests - first, rows
    first, second, rows = asyncio.run(go())
    assert first >= 2 and second == 0 and rows[0]["status"] == "registered"


def test_cache_shares_one_lookup_in_flight_and_skips_failures():
    calls = []

    async def go():
        cache = AV_FAST.TTLCache(60)

        async def slow():
            calls.append(1)
            await asyncio.sleep(0.01)
            return (0, ["x"])
        a, b = await asyncio.gather(cache.get_or_run("k", slow), cache.get_or_run("k", slow))
        await cache.get_or_run("bad", lambda: asyncio.sleep(0, (None, [])), keep=lambda v: v[0] is not None)
        return a, b, cache.get("bad")
    a, b, bad = asyncio.run(go())
    assert a == b == (0, ["x"]) and len(calls) == 1 and bad == (False, None)


def test_cache_expires():
    now = [0.0]
    c = AV_FAST.TTLCache(10, clock=lambda: now[0])
    c.put("k", 1)
    assert c.get("k") == (True, 1)
    now[0] = 11
    assert c.get("k") == (False, None)


def test_single_item_runs_inline_and_bad_items_become_rows():
    async def go():
        seen = []

        async def fn(x):
            seen.append(asyncio.current_task())
            if x == "boom":
                raise RuntimeError("secret detail")
            return {"x": x}
        one = await AV_FAST.map_bounded(["a"], fn, concurrency=5, timeout=1, on_error=lambda i, r: {"x": i, "err": r})
        many = await AV_FAST.map_bounded(["a", "boom"], fn, concurrency=1, timeout=1, on_error=lambda i, r: {"x": i, "err": r})
        return one, many, seen[0] is asyncio.current_task()
    one, many, inline = asyncio.run(go())
    assert one == [{"x": "a"}] and inline
    assert many == [{"x": "a"}, {"x": "boom", "err": "RuntimeError"}]


def test_relay_answers_json_504_before_the_gateway_when_upstream_hangs():
    sys.path.insert(0, str(ROOT / "shared"))
    try:
        relay = importlib.import_module("rapidapi_relay")
    finally:
        sys.path.remove(str(ROOT / "shared"))

    async def hang(tool, inp):
        await asyncio.sleep(3600)

    assert relay.UPSTREAM_TIMEOUT_SECS < 180
    t0 = time.perf_counter()
    status, payload = asyncio.run(relay.handle("rapidapi-bulk-domain-availability-checker", {"X-RapidAPI-Proxy-Secret": "s"},
                                               b'{"domains": ["a.example"]}', {"RAPIDAPI_PROXY_SECRET": "s"},
                                               upstream=hang, store=None, now=None, timeout=0.05))
    assert time.perf_counter() - t0 < 2
    assert status == 504 and payload == {"error": {"code": "timeout", "message": relay.TOO_SLOW, "details": {}}}
    json.dumps(payload)
