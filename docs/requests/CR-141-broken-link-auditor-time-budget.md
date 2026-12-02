# CR-141: broken-link-auditor (Site Migration QA), stop before the run timeout and keep every checked row

**Status:** filed 2 Dec 2026 by DOM Architect, from Gavriel's relay of Dvir's OK (2 Dec 17:47 IST): "3 runs stopped on timeout; raise the timeout or lower the default batch so default input finishes". Build on `main` (CLAUDE.md), one PR from a new `claude/` branch. Touches only `apify-actors/broken-link-auditor/src/runner.py`, `src/main.py`, `README.md` (one sentence), `CHANGELOG.md` and the new test file. **No change to the default timeout, the default Max URLs, any price, pricing, publish or Apify setting.** What is charged is unchanged. Undo = revert. At most 2 review rounds.

## What happened (read-only, from the Apify API; times UTC)
Actor `LMy1jvSaxBuRsQzYd`: 22 runs of ours, 19 SUCCEEDED, 3 TIMED-OUT. The 3 timed-out runs, all build 0.1.6 on 26 Nov:

| run | run timeout set by the caller | ran | dataset rows |
|---|---|---|---|
| `MlwvrBJtjpaBPqpKh` | **12 s** | 11.8 s | 0 |
| `E0a9l6ZtiKNtTVcoL` | **25 s** | 24.9 s | 1 |
| `xv6UxKZSi6oTZOuE2` | **60 s** | 59.8 s | 1 |

Log line of each: "The Actor run has reached the timeout of N seconds, aborting it." All three ran the same input: `mode: crawl`, `startUrls: https://books.toscrape.com/`, `maxPages: 2000`, `maxDepth: 3`. That is a deliberate stress test of the timeout path, not the default input. The actor's own default is **7200 s** (`.actor/actor.json:20-23`; Apify API `defaultRunOptions.timeoutSecs = 7200`), and the default Max URLs is **200** (`.actor/input_schema.json`, `maxPages.default`). The 19 other runs, including the one with the default 7200 s and Max URLs 200 (`80EEgPf0BGeLkkYwi`), succeeded.

### Per-URL time measured from the 22 runs
Startup (container + SDK) is 2.6-3.4 s on every run (a 1-URL list run takes 2.9-3.6 s).

| input | run | URLs | run time | per URL after startup |
|---|---|---|---|---|
| crawl, one host, no external | `bCoPEG5bL4XAXmXUM` | 15 | 7.7 s | about 0.34 s |
| sitemap, one host | `mFIw353hizGOA7eNw` | 5 | 4.8 s | about 0.4 s |
| list, mixed hosts incl. a 45 s delay, 429, 500, bad TLS, dead DNS | `PgqsqVn5WRY4LcATV` | 11 | 74.1 s | 6.5 s (mean response 16 s) |
| list incl. a 25-hop redirect | `PEdBr3cnhu4LwYNbA` | 5 | 107.5 s | 21 s (mean response 18.6 s) |
| crawl with external links checked | `cRHP4YEayTCmEUxgc` | 12 | 40.8 s | 3.2 s (mean response 6.6 s) |

Default input = 200 URLs, concurrency 5 (`runner.py:223`), per-host spacing 0.2 s (`runner.py:224`). Estimates (URLs x seconds per URL / 5):
- all on healthy hosts: 200 x 0.34 / 1 (spacing-bound, about 5 requests a second per host) = **about 70 s**.
- the measured nasty mix (6.5 s per URL): 200 x 6.5 / 5 = **about 260 s**.
- the measured worst (21 s per URL): 200 x 21 / 5 = **about 840 s**.
- theoretical black hole (every URL a host that never answers: 20 s x 4 tries + 14 s back-off, then one GET retry, about 190 s per URL): 200 x 190 / 5 = **about 7,600 s**, just over 7200.

So **the default input finishes with a margin of at least 8x in every measured case, and the default timeout and default batch need no change.** Raising the timeout is not possible past what the caller sets, and lowering Max URLs would only cost users coverage. The only real defect these runs show is below.

## Root cause of the lost rows
`runner.crawl` pushes rows one level behind the checks, so a row can list the links found on the next level (`runner.py`, `crawl()`), and cleans up in a `finally:` that expects asyncio cancellation (`runner.py` "finally:  # normal end, stop, or cancellation (run timeout)"; test `test_crawl_cancelled_on_level_two_keeps_level_zero_and_one`). But Apify does **not** cancel the task on a timeout: the platform stops the container (the `aborting` event is sent only for a graceful abort by a user: <https://docs.apify.com/api/v2/actor-run-abort-post>). The `finally` never runs. In the 25 s and 60 s runs the crawl had finished the first link level (the start page of books.toscrape.com links to roughly 70 pages, which at about 5 a second is well under 25 s; I did not count them, so this is an estimate) and was inside level 2, yet only the start page was in the dataset. A user whose run times out gets almost nothing, and is still charged only for what was pushed. The fix is for the actor to stop itself a little before the platform does.

## What to build
1. `runner.time_budget(environ, now, margin=30.0) -> float | None`: seconds from `now` until `ACTOR_TIMEOUT_AT` (ISO 8601 UTC, e.g. `2022-07-13T14:23:37.281Z`, <https://docs.apify.com/platform/actors/development/programming-interface/environment-variables>), minus `margin`, never below 0; `None` when the variable is missing or not a date.
2. `runner.run(..., time_budget_secs=None)`: when set, stop all checking once that many seconds have passed since `run` started. In-flight requests are cancelled and their URLs are not pushed. The existing end-of-crawl flush must run, so every row already checked is pushed (crawl: levels 0 and 1 in the test; list and sitemap: every finished row). Return `(True, msg)` where `msg` says, in plain words, `Stopped before the run timeout: N URLs checked. Raise the run timeout or lower Max URLs.` (`N URLs` is the count of rows pushed). With `None` nothing changes.
3. `main.py` passes `time_budget_secs=time_budget(os.environ, datetime.now(timezone.utc))`.
4. README: one sentence under the run-options text: the Actor stops itself 30 s before the run timeout and keeps every URL it already checked.
5. Do not change `HostLimiter(0.2)`, the retry policy, concurrency, defaults, categories or charging.

## Tests (the contract)
New file `apify-actors/broken-link-auditor/tests/test_time_budget.py`. On `main` (472e7ce4), 4 of 5 fail (the 5th, `test_no_budget_means_no_change`, guards today's behaviour). I also checked they are satisfiable: a 25-line reference change in a scratch copy makes all 5 pass with the other 39 tests still green. Needs `apify>=4.3,<5`, `httpx`, `defusedxml`, `pytest`.

```python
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
```

## Out of scope
No change to the default run timeout (7200 s) or default Max URLs (200), the per-host spacing, pricing or the Apify listing. No new tool.

## DOM answer (2 Dec 2026): built by the `@claude` run for issue 174, not by DOM

Read and checked against `main`: the analysis holds (the defaults finish with a wide margin; the lost rows come from the platform's hard stop, which never reaches the `finally:`), and the tests fit the code (`test_hardening.site`, and `runner.run` takes `sleep` and `limiter`). Dvir's account opened issue 174, and the `@claude` run is already building it as a PR. **DOM does not build a second copy on `main`**, for the same reason as CR-140.

**One thing Dvir should know before he merges:** `broken-link-auditor` is a live, public, priced Actor. A merge to `main` that touches `apify-actors/broken-link-auditor/**` starts `apify-push` on its own (the live path from issue 105), so **the merge is the live deploy**. The push guard fails the job if visibility, listing text, price, memory (256) or the 7200 s timeout changed, so the CR's "no setting change" is checked. Once it is live, please do one short-timeout run (for example 25 s on the same books.toscrape.com crawl). It should end SUCCEEDED with the "Stopped before the run timeout" message and the first link level in the dataset.
