"""Private RapidAPI proxy copy: Bulk DNS & Email Authentication Checker (DNS-over-HTTPS).

Latency (CR-rapidapi-latency-and-docs-2026-12-14): one domain is 13 to 24 DoH queries; with the shared resolver
(3 tries, httpx timeout=10 per phase, sleeps between) one stuck answer held a domain for ~30 s and the 120 s guard
then failed the whole run. Now every DoH try has a hard total deadline (rapidapi_fast.FastDoh), repeated queries
come from a short cache, and each domain has its own deadline: a slow domain becomes an error row, not a failed run."""
from __future__ import annotations
import asyncio
import os
import time
from datetime import datetime, timezone

import httpx
from apify import Actor

from .core import (analyse_dmarc, analyse_spf, detect_provider, email_score, normalize_domain, parked_hint,
                   parse_mx, unquote_txt, is_null_mx, dkim_has_key)
from .doh import DohResolver
from .rapidapi_cu_breaker import RunMeter
from .rapidapi_caps import tier_from_input, CapError, enforce_dns
from .rapidapi_fast import TIMING, FastDoh, Timing, map_bounded, within

TIME_BUDGET_SECS = 120  # RapidAPI gateway cuts at 180 s; fail before that, never return a partial list


def make_client() -> httpx.AsyncClient:
    """One HTTP/2 connection to the DoH endpoint: far less TLS and CPU work at 256 MB."""
    return httpx.AsyncClient(http2=True, timeout=12, limits=httpx.Limits(max_connections=10, max_keepalive_connections=10))


T = {'A': 1, 'NS': 2, 'CNAME': 5, 'MX': 15, 'TXT': 16, 'AAAA': 28, 'CAA': 257}


def new_row(domain: str) -> dict:
    return {'domain': domain, 'resolves': None, 'a': [], 'aaaa': [], 'ns': [], 'mx': [], 'emailProvider': None,
            'spf': None, 'spfAll': None, 'spfLookups': None, 'dmarc': None, 'dmarcPolicy': None, 'dmarcRua': None,
            'dkimSelectorsFound': [], 'mtaSts': False, 'bimi': False, 'caa': [], 'parkedOrForSale': None,
            'emailScore': 0, 'issues': [], 'error': None}


async def check_domain(r: DohResolver, domain: str, selectors: list[str], include_records: bool) -> dict:
    row = new_row(domain)
    (ns_rc, ns), (mx_rc, mx), (txt_rc, txt), (dm_rc, dm) = await asyncio.gather(
        r.records(domain, 'NS', T['NS']), r.records(domain, 'MX', T['MX']),
        r.records(domain, 'TXT', T['TXT']), r.records('_dmarc.' + domain, 'TXT', T['TXT']))
    if ns_rc is None and mx_rc is None and txt_rc is None:
        row['error'] = 'DNS lookup failed (resolvers unreachable)'
        return row
    if ns_rc == 3:
        row.update(resolves=False, issues=['Domain does not exist in DNS (NXDOMAIN).'])
        return row
    row['resolves'] = True
    row['ns'] = sorted(n.rstrip('.').lower() for n in ns)
    row['parkedOrForSale'] = parked_hint(row['ns'])
    row['mx'] = parse_mx(mx)
    null_mx = is_null_mx(mx)
    row['emailProvider'] = detect_provider(row['mx'])
    txts = [unquote_txt(t) for t in txt]
    dm_txts = [unquote_txt(t) for t in dm]
    spf, spf_all, lookups, spf_issues, spf_score = analyse_spf(txts)
    dmarc, pol, rua, dm_issues, dm_score = analyse_dmarc(dm_txts)
    row.update(spf=spf, spfAll=spf_all, spfLookups=lookups, dmarc=dmarc, dmarcPolicy=pol, dmarcRua=rua)

    async def dkim(sel):
        rc, recs = await r.records(f'{sel}._domainkey.{domain}', 'TXT', T['TXT'])
        if dkim_has_key([unquote_txt(x) for x in recs]):
            return sel
        rc2, cn = await r.records(f'{sel}._domainkey.{domain}', 'CNAME', T['CNAME'])
        if cn:
            rc3, tgt = await r.records(cn[0].rstrip('.'), 'TXT', T['TXT'])
            return sel if dkim_has_key([unquote_txt(x) for x in tgt]) else None
        return None
    extra = [r.records('_mta-sts.' + domain, 'TXT', T['TXT']), r.records('default._bimi.' + domain, 'TXT', T['TXT'])]
    if include_records:
        extra += [r.records(domain, 'A', T['A']), r.records(domain, 'AAAA', T['AAAA']), r.records(domain, 'CAA', T['CAA'])]
    probe = 'zz-nonexistent-probe-7x1q'
    dk_res, extra_res = await asyncio.gather(asyncio.gather(*(dkim(s) for s in selectors + [probe])), asyncio.gather(*extra))
    wildcard = dk_res[-1] is not None
    row['dkimSelectorsFound'] = [] if wildcard else [s for s in dk_res[:-1] if s]
    row['mtaSts'] = any('v=stsv1' in unquote_txt(x).lower() for x in extra_res[0][1])
    row['bimi'] = any('v=bimi1' in unquote_txt(x).lower() for x in extra_res[1][1])
    if include_records:
        row['a'], row['aaaa'], row['caa'] = extra_res[2][1], extra_res[3][1], extra_res[4][1]
    issues = []
    if wildcard:
        issues.append('Wildcard DKIM record answers every selector - DKIM selectors could not be verified.')
    if null_mx:
        issues.append('Null MX (RFC 7505): the domain declares it accepts no email.')
    elif not row['mx']:
        issues.append('No MX records - the domain cannot receive email.')
    if not row['mx']:
        if not spf or spf_all != '-all':
            issues.append("Domain does not receive mail: publish 'v=spf1 -all' and DMARC p=reject to stop spoofing.")
    issues += spf_issues + dm_issues
    if row['mx'] and not row['dkimSelectorsFound'] and not wildcard:
        issues.append('No DKIM key found on common selectors (add your provider\'s selector to check).')
    row['issues'] = issues
    row['emailScore'] = email_score(bool(row['mx']), spf_score, dm_score, bool(row['dkimSelectorsFound']), row['mtaSts'], row['bimi'])
    return row


async def check_all(domains: list[str], client: httpx.AsyncClient, *, selectors: list[str], include_records: bool,
                    concurrency: int = 10, budget: float | None = None, timing: Timing = TIMING):
    """(rows in input order, count done), or (None, count done) when the whole-call budget ran out (no partial list).
    A domain over timing.item, or one that raises, is an error row; nothing here waits past a deadline."""
    r = FastDoh(client, timing)
    done = 0

    async def one(d: str) -> dict:
        nonlocal done
        row = await within(timing.item, check_domain(r, d, selectors, include_records), lambda: dict(
            new_row(d), error=f'DNS lookup timed out after {timing.item:g} s; try this domain again'))
        row['checkedAt'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
        done += 1
        return row

    def failed(d: str, reason: str) -> dict:
        row = dict(new_row(d), error=f'DNS lookup failed ({reason}); try this domain again')
        row['checkedAt'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
        return row
    rows = await within(budget, map_bounded(domains, one, concurrency=concurrency, timeout=None, on_error=failed),
                        lambda: None)
    return rows, done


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
    started = time.monotonic()
    selectors = [s.strip() for s in (inp.get('dkimSelectors') or []) if s and s.strip()] or ['google', 'selector1', 'selector2', 'default']
    include_records = inp.get('includeRecords', True)
    domains, invalid = [], []
    for raw in inp.get('domains') or []:
        d = normalize_domain(raw)
        (domains if d else invalid).append(d or raw)
    domains = list(dict.fromkeys(domains))
    try:
        enforce_dns(inp, len(domains), tier)  # reject over-cap input: no client, no DoH
    except CapError as e:
        await Actor.fail(status_message=str(e))
        return
    conc = int(inp.get('concurrency') or 10)
    if not domains:
        await Actor.fail(status_message='Please add at least one domain, URL or email in the Domains field.')
        return
    Actor.log.info(f'Checking {len(domains)} domains ({len(invalid)} invalid skipped).')
    budget = TIME_BUDGET_SECS - (time.monotonic() - started)
    async with make_client() as client:
        results, done = await check_all(domains, client, selectors=selectors, include_records=include_records,
                                        concurrency=conc, budget=budget)
    if results is None:
        await Actor.fail(status_message=f'Time limit: checked {done} of {len(domains)} domains in {TIME_BUDGET_SECS} s. '
                                        'Send fewer domains (at most 100) per call.')
        return
    for row in results:  # success only: rows are pushed once the whole list is checked
        await Actor.push_data(row)
    await Actor.set_status_message(f'Done: {done} domains checked.')
