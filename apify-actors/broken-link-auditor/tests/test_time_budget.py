"""Soft run budget: stop before the platform's hard timeout so every checked row is kept (Dvir-approved, 2 Dec 2026).

Evidence: runs MlwvrBJtjpaBPqpKh (12 s), E0a9l6ZtiKNtTVcoL (25 s) and xv6UxKZSi6oTZOuE2 (60 s) were started with an explicit short
run timeout on a 2000-page crawl of books.toscrape.com. They ended TIMED-OUT with 0, 1 and 1 dataset rows, although the crawl
had checked the whole first link level. Apify sends no event on a timeout (the `aborting` event exists only for a graceful user
abort), so the asyncio cleanup in runner.crawl never runs. The Actor must stop itself, using ACTOR_TIMEOUT_AT."""
import asyncio
import pathlib
import sys
import time
from datetime import datetime, timezone

import httpx

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src import runner  # noqa: E402
from src.polite import HostLimiter  # noqa: E402
from test_hardening import site  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]


async def nosleep(_):
    return None


def _drive(inp, handler, **kw):
    pushed = []

    async def push(row, charge):
        pushed.append(row["url"])
        return False

    async def status(_):
        return None

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False) as c:
            return await runner.run(inp, client=c, push=push, set_status=status, sleep=nosleep,
                                    limiter=HostLimiter(0, sleep=nosleep), **kw)
    t = time.monotonic()
    res = asyncio.run(go())
    return res, pushed, time.monotonic() - t


def test_time_budget_reads_actor_timeout_at_and_keeps_a_margin():
    now = datetime(2026, 12, 2, 12, 0, 0, tzinfo=timezone.utc)
    env = {"ACTOR_TIMEOUT_AT": "2026-12-02T12:10:00.000Z"}
    assert runner.time_budget(env, now) == 570.0               # 600 s left minus the default 30 s margin
    assert runner.time_budget(env, now, margin=60.0) == 540.0
    assert runner.time_budget({"ACTOR_TIMEOUT_AT": "2026-12-02T11:00:00.000Z"}, now) == 0.0   # already past: never negative
    assert runner.time_budget({}, now) is None                  # local runs and tests: no budget
    assert runner.time_budget({"ACTOR_TIMEOUT_AT": "not a date"}, now) is None


def test_crawl_stops_at_the_budget_and_keeps_levels_zero_and_one():
    class Slow(httpx.AsyncBaseTransport):
        async def handle_async_request(self, req):
            if req.url.path == "/l2a":
                await asyncio.sleep(60)              # level 2 is in flight when the budget ends
            return site(req)

    pushed = []

    async def push(row, charge):
        pushed.append(row["url"])
        return False

    async def status(_):
        return None

    async def go():
        async with httpx.AsyncClient(transport=Slow(), follow_redirects=False) as c:
            return await runner.run({"startUrls": ["https://ex.com/"], "mode": "crawl", "maxDepth": 5}, client=c, push=push,
                                    set_status=status, limiter=HostLimiter(0, sleep=nosleep), time_budget_secs=0.5)
    t = time.monotonic()
    ok, msg = asyncio.run(go())
    assert time.monotonic() - t < 5                      # did not wait for the 60 s request
    assert ok is True
    assert pushed == ["https://ex.com/", "https://ex.com/l1a", "https://ex.com/l1b"]
    assert "run timeout" in msg and "3 URLs" in msg      # plain words: why it stopped and how much was done


def test_list_mode_stops_at_the_budget_and_keeps_finished_rows():
    class Slow(httpx.AsyncBaseTransport):
        async def handle_async_request(self, req):
            if req.url.path.startswith("/slow"):
                await asyncio.sleep(60)
            return httpx.Response(200, headers={"content-type": "text/html"}, text="ok")

    pushed = []

    async def push(row, charge):
        pushed.append(row["url"])
        return False

    async def status(_):
        return None

    async def go():
        async with httpx.AsyncClient(transport=Slow(), follow_redirects=False) as c:
            return await runner.run({"startUrls": [f"https://ex.com/{p}" for p in ("a", "b", "slow1", "slow2", "c")], "mode": "list"},
                                    client=c, push=push, set_status=status, limiter=HostLimiter(0, sleep=nosleep), time_budget_secs=0.5)
    t = time.monotonic()
    ok, msg = asyncio.run(go())
    assert time.monotonic() - t < 5 and ok is True
    assert sorted(pushed) == ["https://ex.com/a", "https://ex.com/b", "https://ex.com/c"]
    assert "run timeout" in msg and "3 URLs" in msg


def test_no_budget_means_no_change():
    (ok, msg), pushed, _ = _drive({"startUrls": ["https://ex.com/"], "mode": "crawl", "maxDepth": 5}, site)
    assert ok and pushed == ["https://ex.com/", "https://ex.com/l1a", "https://ex.com/l1b", "https://ex.com/l2a", "https://ex.com/l3a"]
    assert "run timeout" not in msg


def test_adapter_passes_the_budget_from_the_environment():
    src = (ROOT / "src" / "main.py").read_text()
    assert "time_budget(" in src and "time_budget_secs=" in src


def test_early_stop_status_count_equals_rows_saved():
    """Addendum D: a stop during a push must not leave the status count above the saved rows (74 counted, 68 saved)."""
    saved = []

    async def push(row, charge):
        await asyncio.sleep(0.05)       # the budget ends while pushes are in flight
        saved.append(row["url"])
        return False

    async def status(_):
        return None

    async def go(inp):
        async with httpx.AsyncClient(transport=httpx.MockTransport(site), follow_redirects=False) as c:
            return await runner.run(inp, client=c, push=push, set_status=status, limiter=HostLimiter(0, sleep=nosleep),
                                    time_budget_secs=budget)
    for mode, budget in (("crawl", 0.07), ("crawl", 0.12), ("crawl", 0.2), ("list", 0.07)):
        saved.clear()
        urls = [f"https://ex.com/{p}" for p in ("a", "b", "c", "d")] if mode == "list" else ["https://ex.com/"]
        ok, msg = asyncio.run(go({"startUrls": urls, "mode": mode, "maxDepth": 5}))
        assert ok is True
        assert len(saved) == len(set(saved))                 # no row saved twice
        assert f"{len(saved)} URLs" in msg, (mode, budget, msg, saved)
