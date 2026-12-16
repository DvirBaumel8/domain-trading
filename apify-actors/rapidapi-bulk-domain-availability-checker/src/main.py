"""Private RapidAPI proxy copy: Bulk Domain Availability Checker - DNS pre-check, RDAP (official registry) confirmation.

Latency (CR-rapidapi-latency-and-docs-2026-12-14): the IANA RDAP bootstrap loads in the background while DNS runs
(it used to be two serial IANA downloads with a 20 s timeout before the first lookup), the bundled TLD list is used
unless a TLD is missing from it, every DoH try and RDAP lookup has a hard total deadline (rapidapi_fast), and repeated
names are answered from a short in-memory cache."""
from __future__ import annotations
import asyncio
import os
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx
from apify import Actor

from .doh import DohResolver
from .rdap import EXTRA_RDAP, HostThrottle, rdap_lookup  # noqa: F401  (shared/rdap.py; names kept for tests)
from .rapidapi_cu_breaker import RunMeter
from .rapidapi_caps import tier_from_input, CapError, enforce_availability, enforce_availability_input
from .rapidapi_fast import CACHE, TIMING, FastDoh, Timing, map_bounded, within
from .core import (TLD_LIST_URL, bundled_tlds, generate_candidates, index_bootstrap, is_valid_tld_list,
                   normalize_domain, parked_hint, parse_tld_list, rdap_base_for, should_push)

BOOTSTRAP_URL = 'https://data.iana.org/rdap/dns.json'
UA = 'Mozilla/5.0 (compatible; ApifyDomainAvailability/0.1; +https://apify.com)'
RDAP_MIN_INTERVAL = TIMING.throttle  # seconds between requests to the same registry host (~3/s)
BOOTSTRAP_TTL = 86400  # the IANA RDAP bootstrap changes rarely: one fetch a day per process
BUNDLED_TLDS = frozenset(bundled_tlds())


async def dns_check(resolver: DohResolver, domain: str) -> tuple[str, list[str]]:
    """Return ('nxdomain'|'has_ns'|'no_ns'|'error', nameservers)."""
    rcode, ns = await resolver.records(domain, 'NS', 2)
    if rcode is None:
        return 'error', []
    if rcode == 3:
        return 'nxdomain', []
    if rcode == 0 and ns:
        return 'has_ns', sorted(n.rstrip('.').lower() for n in ns)
    if rcode == 0:
        return 'no_ns', []
    return 'error', []


async def _fetch(client: httpx.AsyncClient, url: str, timing: Timing):
    """One IANA file, cut at timing.setup; None on any failure."""
    try:
        r = await within(timing.setup, client.get(url), lambda: None)
    except httpx.HTTPError:
        return None
    return r if r is not None and r.status_code == 200 else None


async def load_tlds(client: httpx.AsyncClient, timing: Timing = TIMING) -> set[str]:
    """IANA TLD list, fetched only when a name's TLD is not in the bundled copy; the bundled copy is the fallback."""
    r = await _fetch(client, TLD_LIST_URL, timing)
    tlds = parse_tld_list(r.text) if r is not None else set()
    return tlds if is_valid_tld_list(tlds) else BUNDLED_TLDS


async def load_bootstrap(client: httpx.AsyncClient, timing: Timing = TIMING) -> dict:
    """IANA RDAP bootstrap, cached for a day; DNS-only mode (plus EXTRA_RDAP) when it does not come in time."""
    async def fetch() -> dict:
        r = await _fetch(client, BOOTSTRAP_URL, timing)
        try:
            return index_bootstrap(r.json()) if r is not None else {}
        except ValueError:
            return {}
    boot = dict(await CACHE.get_or_run(('rdap-bootstrap',), fetch, keep=bool, ttl=BOOTSTRAP_TTL))
    for tld, url in EXTRA_RDAP.items():
        boot.setdefault(tld, url)
    return boot


class _NoWait:
    async def wait(self, host: str) -> None:
        return None


async def rdap_bounded(client: httpx.AsyncClient, throttle: HostThrottle, base: str, domain: str, timing: Timing = TIMING):
    """shared rdap_lookup in at most timing.rdap_tries attempts, each after its registry throttle slot and cut at
    timing.rdap_try: its own policy (4 tries, sleeps of 1-4 s and 3-9 s) let one name take ~100 s. Conclusive
    answers (200, 404) are cached."""
    async def go():
        res = (None, None, 'RDAP timeout')
        for _ in range(max(1, timing.rdap_tries)):
            await throttle.wait(urlparse(base).netloc)
            res = await within(timing.rdap_try, rdap_lookup(client, _NoWait(), base, domain),
                               lambda: (None, None, 'RDAP timeout'))
            if res[0] in (200, 404) or res[2] not in ('RDAP timeout', 'RDAP retries exhausted'):
                return res
        return res
    return await CACHE.get_or_run(('rdap', domain), go, keep=lambda v: v[0] in (200, 404), ttl=timing.cache_ttl)


def new_row(domain: str, kw: str | None) -> dict:
    return dict(domain=domain, tld=domain.rsplit('.', 1)[-1], length=len(domain.split('.')[0]),
                keyword=kw, available=None, status='unknown', method='dns', hasDns=None,
                nameservers=[], registrar=None, createdDate=None, expiryDate=None,
                domainAgeYears=None, rdapStatus=[], parkedOrForSale=None, error=None)


def stamp(row: dict) -> dict:
    row['checkedAt'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
    return row


async def check_domain(domain: str, kw: str | None, *, resolver: DohResolver, client: httpx.AsyncClient,
                       throttle: HostThrottle, bootstrap, valid_tlds: set[str], lookup_registered: bool,
                       timing: Timing = TIMING) -> dict:
    """Build one result row (no pushing, no charging). `bootstrap` is a dict or a task that gives one."""
    row = new_row(domain, kw)
    if row['tld'] not in valid_tlds:
        row.update(status='invalid_tld', error=f".{row['tld']} is not a TLD in the IANA root zone list")
        return stamp(row)
    dstate, ns = await dns_check(resolver, domain)
    row['hasDns'] = dstate == 'has_ns' if dstate != 'error' else None
    row['nameservers'] = ns
    row['parkedOrForSale'] = parked_hint(ns)
    need_rdap = dstate in ('nxdomain', 'no_ns', 'error') or lookup_registered
    if dstate == 'has_ns':
        row.update(available=False, status='registered')
    if need_rdap and not isinstance(bootstrap, dict):
        bootstrap = await bootstrap
    base = rdap_base_for(domain, bootstrap) if need_rdap else None
    if need_rdap and base:
        code, info, err = await rdap_bounded(client, throttle, base, domain, timing)
        if code == 404 and dstate != 'has_ns':
            row.update(available=True, status='available', method='rdap')
        elif code == 200:
            info = {k: v for k, v in info.items() if k != 'rdapNameservers'}
            row.update(info)
            row.update(available=False, status='registered', method='rdap')
        elif dstate != 'has_ns':
            row['error'] = err or 'RDAP inconclusive'
    elif need_rdap and not base and dstate != 'has_ns':
        if dstate == 'nxdomain':
            row.update(available=None, status='likely_available', method='dns')
            row['error'] = 'No RDAP server for this TLD - DNS says the name does not exist, but the registry could not confirm it. Verify at a registrar'
        else:
            row['error'] = 'No RDAP server for this TLD and no DNS answer'
    return stamp(row)


async def check_all(items: list[tuple[str, str | None]], client: httpx.AsyncClient, *, lookup_registered: bool = False,
                    concurrency: int = 20, throttle: HostThrottle | None = None, timing: Timing = TIMING) -> list[dict]:
    """One row per item, in input order; never raises for one bad item and never waits past the lookup deadlines.
    The RDAP bootstrap is fetched in the background while DNS runs; the TLD list only for a TLD not bundled."""
    resolver = FastDoh(client, timing)
    throttle = throttle or HostThrottle(timing.throttle)
    boot = asyncio.ensure_future(load_bootstrap(client, timing))
    try:
        valid = BUNDLED_TLDS
        if any(d.rsplit('.', 1)[-1] not in valid for d, _ in items):
            valid = valid | await load_tlds(client, timing)

        def failed(item, reason: str) -> dict:
            row = new_row(*item)
            row['error'] = f'Lookup failed ({reason}); try this name again'
            return stamp(row)

        return await map_bounded(items, lambda it: check_domain(
            it[0], it[1], resolver=resolver, client=client, throttle=throttle, bootstrap=boot, valid_tlds=valid,
            lookup_registered=lookup_registered, timing=timing), concurrency=concurrency, timeout=None, on_error=failed)
    finally:
        if not boot.done():
            boot.cancel()
        await asyncio.gather(boot, return_exceptions=True)


async def main() -> None:
    async with Actor:
        inp = await Actor.get_input() or {}
        tier = tier_from_input(inp, os.environ)
        meter = RunMeter(Actor, tier, os.environ)
        if await meter.blocked(datetime.now(timezone.utc)):
            return  # this plan's daily capacity is used up: no work
        try:
            await run(inp, tier)
        finally:
            await meter.finish(datetime.now(timezone.utc))


async def run(inp: dict, tier: str) -> None:
    """The work of one run, after the breaker gate. Caps for `tier` are checked first, before any network."""
    try:
        max_names = enforce_availability_input(inp, tier)  # list/number caps first: no name generation, no network
    except CapError as e:
        await Actor.fail(status_message=str(e))
        return
    only_available = bool(inp.get('onlyAvailable'))
    include_likely = bool(inp.get('includeLikelyAvailable'))
    lookup_registered = bool(inp.get('lookupRegistered'))

    items: list[tuple[str, str | None]] = []
    seen: set[str] = set()
    invalid: list[str] = []
    over_cap = False  # set once one name beyond max_names was collected; collection stops there, never truncates
    for raw in inp.get('domains') or []:
        d = normalize_domain(raw)
        if not d:
            invalid.append(str(raw))
        elif d not in seen:
            seen.add(d)
            items.append((d, None))
            if len(items) > max_names:
                over_cap = True
                break
    if not over_cap:
        for d, kw in generate_candidates(inp.get('keywords'), inp.get('tlds') or ['com'],
                                         inp.get('prefixes'), inp.get('suffixes')):
            if d not in seen:
                seen.add(d)
                items.append((d, kw))
                if len(items) > max_names:
                    break
    try:
        enforce_availability(inp, len(items), tier)  # raises the unique / maxDomains error when over cap
    except CapError as e:
        await Actor.fail(status_message=str(e))
        return
    concurrency = int(inp.get('concurrency') or 20)
    if not items:
        # Empty input, not an over-cap one: status message + STATUS record (never pushed), exit 0, as in the public actor.
        if inp.get('domains') or inp.get('keywords'):
            msg = 'No valid domains or keywords in input.'
        else:
            msg = 'Please add at least one domain in Domains, or a keyword in Keywords.'
        if invalid:
            await Actor.set_value('INVALID_INPUTS', invalid[:5000])
        await Actor.set_status_message(msg)
        await Actor.set_value('STATUS', {'ok': False, 'reason': 'invalid_input', 'message': msg})
        return
    Actor.log.info(f'Checking {len(items)} domains ({len(invalid)} invalid inputs skipped).')

    async with httpx.AsyncClient(timeout=10, headers={'User-Agent': UA, 'Accept': 'application/rdap+json'},
                                 follow_redirects=True) as client:
        rows = await check_all(items, client, lookup_registered=lookup_registered, concurrency=concurrency,
                               throttle=HostThrottle(RDAP_MIN_INTERVAL))
    counts = {'available': 0, 'likely_available': 0, 'registered': 0, 'unknown': 0, 'invalid_tld': 0}
    for row in rows:
        counts[row['status']] = counts.get(row['status'], 0) + 1
        if row['status'] == 'invalid_tld':
            invalid.append(row['domain'])
        if should_push(row, only_available, include_likely):
            await Actor.push_data(row)
    if invalid:
        # Not charged, so users are never billed for bad input lines.
        await Actor.set_value('INVALID_INPUTS', invalid[:5000])
        Actor.log.warning(f'{len(invalid)} invalid inputs skipped (saved to key-value store as INVALID_INPUTS).')
    msg = (f"Done: {len(rows)} checked - {counts['available']} available, {counts['likely_available']} likely available, "
           f"{counts['registered']} registered, {counts['unknown']} unknown, {counts['invalid_tld']} invalid TLD.")
    Actor.log.info(msg)
    await Actor.set_status_message(msg)
