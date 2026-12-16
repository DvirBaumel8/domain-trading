"""Bounded, cached lookups for the RapidAPI copies (CR-rapidapi-latency-and-docs-2026-12-14).

Vendored only into rapidapi-bulk-domain-availability-checker and rapidapi-bulk-dns-email-auth-checker; the public
actors keep shared/doh.py unchanged. Why the old path was slow: DohResolver tries 3 times with httpx timeout=10, which
is per phase (connect, read, ...) and not a total, and sleeps between tries, so one stuck resolver answer could cost
~30 s, and nothing bounded a whole item. Here every DoH try has a hard total deadline, the other resolver is asked
when the first is slow or fails (hedged request), answers are cached for a short time (identical lookups in flight are shared), and `map_bounded`
runs items with bounded concurrency and a per-item deadline, so an item ends as an error row instead of a hang.
`Timing.scaled(k)` lets the offline benchmark run the same deadlines k times faster.
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, fields, replace

import httpx

from .doh import DOH_ENDPOINTS, DohResolver


@dataclass(frozen=True)
class Timing:
    """Deadlines in seconds. Sized for the targets: p95 at most 5 s for 1 item and 15 s for 10 items."""
    doh_try: float = 1.5       # one DoH request, total (connect + TLS + answer)
    doh_hedge: float = 0.4     # Google starts when Cloudflare has not answered by then (or failed)
    doh_tries: int = 2         # Cloudflare, then Google
    rdap_try: float = 2.0      # one RDAP attempt, total, after its registry throttle slot
    rdap_tries: int = 2        # a hang or a 429 gets one fresh attempt instead of the shared 3-9 s back-off
    setup: float = 2.5         # one IANA file fetch at run start (bundled copy or DNS-only mode on a miss)
    item: float = 10.0         # one whole item (DNS checker); the item becomes an error row
    throttle: float = 0.35     # seconds between requests to one RDAP registry host (~3/s)
    cache_ttl: float = 300.0   # repeated names: answers are reused for 5 minutes

    def scaled(self, k: float) -> 'Timing':
        """Every duration times k (the count of tries stays)."""
        return replace(self, **{f.name: getattr(self, f.name) * k for f in fields(self) if f.type in ('float', float)})


TIMING = Timing()


class TTLCache:
    """Small in-memory cache with a time-to-live; concurrent callers of one missing key share one lookup."""

    def __init__(self, ttl: float, maxsize: int = 20000, clock=time.monotonic):
        self.ttl, self.maxsize, self.clock = ttl, maxsize, clock
        self.data: dict = {}
        self.inflight: dict = {}

    def clear(self) -> None:
        self.data.clear()
        self.inflight.clear()

    def get(self, key):
        """(True, value) on a live entry, else (False, None)."""
        hit = self.data.get(key)
        if hit is None:
            return False, None
        expires, value = hit
        if expires <= self.clock():
            self.data.pop(key, None)
            return False, None
        return True, value

    def put(self, key, value, ttl: float | None = None) -> None:
        if len(self.data) >= self.maxsize:
            now = self.clock()
            for k in [k for k, (exp, _) in self.data.items() if exp <= now]:
                del self.data[k]
            while len(self.data) >= self.maxsize:
                self.data.pop(next(iter(self.data)))
        self.data[key] = (self.clock() + (self.ttl if ttl is None else ttl), value)

    async def get_or_run(self, key, factory, keep=lambda v: True, ttl: float | None = None):
        """Cached value, or the result of `await factory()` (stored when keep(value)); one lookup per key at a time."""
        ok, value = self.get(key)
        if ok:
            return value
        loop = asyncio.get_running_loop()
        fut = self.inflight.get(key)
        if fut is not None and fut.get_loop() is loop:
            try:
                return await asyncio.shield(fut)
            except asyncio.CancelledError:
                if not fut.cancelled() or asyncio.current_task().cancelling():
                    raise
                # the first caller hit its own deadline: this caller looks the key up itself
        fut = loop.create_future()
        self.inflight[key] = fut
        try:
            value = await factory()
        except BaseException as e:
            if not fut.done():
                if isinstance(e, asyncio.CancelledError):
                    fut.cancel()
                else:
                    fut.set_exception(e)
                    fut.exception()  # mark retrieved: a waiter may not exist
            raise
        else:
            if keep(value):
                self.put(key, value, ttl)
            fut.set_result(value)
            return value
        finally:
            if self.inflight.get(key) is fut:
                del self.inflight[key]


CACHE = TTLCache(TIMING.cache_ttl)


class FastDoh(DohResolver):
    """DohResolver with a hard total deadline per try, a hedged second resolver instead of sleep-and-retry,
    and the short cache."""

    def __init__(self, client: httpx.AsyncClient, timing: Timing = TIMING, cache: TTLCache = CACHE):
        super().__init__(client, retries=timing.doh_tries)
        self.timing, self.cache = timing, cache

    async def query(self, name: str, rtype: str) -> tuple[int | None, list[dict]]:
        key = ('doh', name.lower().rstrip('.'), rtype)
        return await self.cache.get_or_run(key, lambda: self._query(name, rtype), keep=lambda v: v[0] is not None,
                                           ttl=self.timing.cache_ttl)

    async def _ask(self, ep: str, name: str, rtype: str) -> tuple[int | None, list[dict]]:
        r = await self.client.get(ep, params={'name': name, 'type': rtype}, headers={'accept': 'application/dns-json'},
                                  timeout=self.timing.doh_try)
        if r.status_code != 200:
            raise ValueError(f'HTTP {r.status_code}')
        j = r.json()
        return j.get('Status'), j.get('Answer') or []

    async def _query(self, name: str, rtype: str) -> tuple[int | None, list[dict]]:
        """Hedged: Cloudflare first; Google starts when Cloudflare fails or has not answered within doh_hedge.
        The first good answer wins and the other request is cancelled. Total at most doh_hedge + doh_try."""
        loop = asyncio.get_running_loop()
        eps = [DOH_ENDPOINTS[i % len(DOH_ENDPOINTS)] for i in range(max(1, self.retries))]
        pending: set = set()
        tasks: list = []
        try:
            for i, ep in enumerate(eps):
                tasks.append(asyncio.ensure_future(asyncio.wait_for(self._ask(ep, name, rtype), self.timing.doh_try)))
                pending.add(tasks[-1])
                last = i == len(eps) - 1
                start_next = None if last else loop.time() + self.timing.doh_hedge
                while pending:
                    wait = None if start_next is None else start_next - loop.time()
                    if wait is not None and wait <= 0:
                        break
                    done, pending = await asyncio.wait(pending, timeout=wait, return_when=asyncio.FIRST_COMPLETED)
                    for d in done:
                        if not d.cancelled() and d.exception() is None:
                            return d.result()
                    if not last:
                        break  # a failure or the hedge delay: start the other resolver now
            return None, []
        finally:
            for t in tasks:
                t.cancel()  # no-op on a finished one
            await asyncio.gather(*tasks, return_exceptions=True)  # also marks every failure as seen


async def within(seconds: float | None, coro, on_timeout):
    """await coro, or on_timeout() once `seconds` pass (None = no deadline)."""
    try:
        return await (coro if seconds is None else asyncio.wait_for(coro, seconds))
    except TimeoutError:
        return on_timeout()


async def map_bounded(items: list, fn, *, concurrency: int, timeout: float | None, on_error) -> list:
    """[fn(item)] in input order: at most `concurrency` at once, each cut at `timeout` (counted from its start).
    A failure or a timeout becomes on_error(item, reason). One item runs inline: no semaphore, no extra task."""
    async def one(it):
        try:
            return await within(timeout, fn(it), lambda: on_error(it, 'timeout'))
        except asyncio.CancelledError:
            raise
        except Exception as e:  # noqa: BLE001 - one bad item never fails the call
            return on_error(it, f'{type(e).__name__}')
    if len(items) == 1:
        return [await one(items[0])]
    sem = asyncio.Semaphore(max(1, int(concurrency)))

    async def gated(it):
        async with sem:
            return await one(it)
    return list(await asyncio.gather(*(gated(it) for it in items)))
