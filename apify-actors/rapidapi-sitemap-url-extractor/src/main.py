"""Private RapidAPI proxy copy: Sitemap URL Extractor: discover sitemaps, walk indexes, output every page URL."""
from __future__ import annotations
import asyncio
import os
import re
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit

import httpx
from apify import Actor

from . import ssrf_guard
from .core import (COMMON_PATHS, failure_reason, looks_like_sitemap, normalize_start, valid_modified_since, parse_sitemap, passes_filters, site_root, sitemaps_from_robots, time_budget)
from .rapidapi_cu_breaker import RunMeter
from .rapidapi_caps import tier_from_input, CapError, enforce_sitemap, sitemap_url_cap

_clock = time.monotonic
CHUNK = 500
UA = 'Mozilla/5.0 (compatible; ApifySitemapExtractor/0.1; +https://apify.com)'
MAX_BYTES = 60 * 1024 * 1024


async def fetch(client: httpx.AsyncClient, url: str, site: str) -> tuple[int | None, bytearray]:
    """GET at most MAX_BYTES. Only public addresses on `site` (robots.txt, sitemaps, every redirect hop)."""
    last = None
    for attempt in range(3):
        try:
            async with ssrf_guard.stream(client, 'GET', url, site=site) as r:
                if r.status_code in (429, 500, 502, 503, 504):
                    wait = True
                else:
                    wait, buf = False, bytearray()
                    async for part in r.aiter_bytes():  # read at most MAX_BYTES, never the whole body
                        buf += part
                        if len(buf) >= MAX_BYTES:
                            break
                    del buf[MAX_BYTES:]
                    return r.status_code, buf  # no copy: one body in memory at a time
            if wait:
                await asyncio.sleep(2 * (attempt + 1))
                continue
        except ssrf_guard.Blocked:
            Actor.log.warning(f'{url}: {ssrf_guard.MESSAGE} on this site')
            return None, bytearray()
        except httpx.HTTPError as e:
            last = e
            await asyncio.sleep(1 + attempt)
    if last is not None:
        Actor.log.warning(f'{url}: could not connect ({failure_reason(last)})')
    return None, bytearray()


def site_host(start: str) -> str:
    return urlsplit(site_root(start)).hostname or ''


async def discover(client, start: str) -> list[str]:
    if looks_like_sitemap(start) and start.startswith('http'):
        return [start]
    root, site = site_root(start), site_host(start)
    found: list[str] = []
    code, body = await fetch(client, root + '/robots.txt', site)
    if code == 200:
        found = sitemaps_from_robots(body.decode('utf-8', 'ignore'), root)
    if not found:
        for p in COMMON_PATHS:
            code, body = await fetch(client, root + p, site)
            if code == 200 and parse_sitemap(body, limit=1)[0] != 'invalid':
                found.append(root + p)
                break
    return found


async def check_status(client, url: str) -> tuple[int | None, str | None]:
    """Status and final URL; (None, None) for a blocked address (never contacted) or a failed request."""
    try:
        for method in ('HEAD', 'GET'):
            async with ssrf_guard.stream(client, method, url) as r:
                if method == 'GET' or r.status_code not in (405, 403, 501):
                    return r.status_code, r.final_url
    except (ssrf_guard.Blocked, httpx.HTTPError):
        return None, None


async def invalid_input_exit(msg: str) -> None:
    """Bad (not over-cap) input, as in the public actor: status message plus a STATUS record, exit 0."""
    await Actor.set_status_message(msg)
    await Actor.set_value('STATUS', {'ok': False, 'reason': 'invalid_input', 'message': msg})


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
    # accept the Apify requestListSources shape too
    raw = [s if isinstance(s, str) else (s.get('url') if isinstance(s, dict) else None) for s in inp.get('startUrls') or []]
    starts, invalid = [], []
    for r in raw:
        if r is None or (isinstance(r, str) and not r.strip()):
            continue
        n = normalize_start(r)
        (starts if n else invalid).append(n or str(r))
    starts = list(dict.fromkeys(starts))
    try:
        enforce_sitemap(inp, len(starts), tier)  # reject over-cap input before any network
    except CapError as e:
        await Actor.fail(status_message=str(e))
        return
    since_raw = inp.get('modifiedSince')
    if since_raw is not None and not valid_modified_since(str(since_raw)):
        await invalid_input_exit('modifiedSince must look like 2026-01-31')
        return
    if invalid:
        await Actor.set_value('INVALID_INPUTS', invalid[:5000])
        Actor.log.warning(f'{len(invalid)} invalid start URL(s) skipped (saved to INVALID_INPUTS).')
    if not starts:
        await invalid_input_exit('Add at least one website or sitemap URL.')
        return
    total_cap = sitemap_url_cap(inp, tier)  # per site and in total
    max_urls = int(inp.get('maxUrlsPerSite') or total_cap)
    max_maps = int(inp.get('maxSitemaps') or 10)
    try:
        include = re.compile(inp['includeRegex']) if inp.get('includeRegex') else None
        exclude = re.compile(inp['excludeRegex']) if inp.get('excludeRegex') else None
    except re.error as e:
        await invalid_input_exit(f'Invalid regex: {e}')
        return
    since = (inp.get('modifiedSince') or '').strip()[:10] or None
    check = bool(inp.get('checkStatus'))
    budget = time_budget(os.environ, datetime.now(timezone.utc))
    deadline = None if budget is None else _clock() + budget
    total = 0
    stop = False
    timed_out = False
    pushed = 0
    async with httpx.AsyncClient(timeout=30, follow_redirects=False, headers={'User-Agent': UA}) as client:
        for start in starts:
            if stop or total >= total_cap:
                break  # total URL cap reached: do not start discovery of the next start URL
            site_cap = min(max_urls, total_cap - total)
            maps = await discover(client, start)
            if not maps:
                Actor.log.warning(f'{start}: no sitemap found (robots.txt and common paths checked).')
                continue
            queue, seen_maps, seen_urls, site_count = list(maps), set(), set(), 0
            while queue and site_count < site_cap and len(seen_maps) < max_maps and not stop:
                sm = queue.pop(0)
                if sm in seen_maps:
                    continue
                seen_maps.add(sm)
                code, body = await fetch(client, sm, site_host(start))
                if code != 200:
                    if code is not None:  # a failed connection was already logged by fetch()
                        Actor.log.warning(f'{sm}: HTTP {code}')
                    continue
                picked: set[str] = set()

                def accept(e, picked=picked, seen=seen_urls):
                    if e['url'] in seen or e['url'] in picked or not passes_filters(e, include, exclude, since):
                        return False
                    picked.add(e['url'])
                    return True
                kind, items = parse_sitemap(body, accept=accept, limit=site_cap - site_count)
                del body
                if kind == 'index':
                    queue.extend(u for u in items if u not in seen_maps)
                    continue
                batch = []
                for e in items:
                    if site_count >= site_cap:
                        break
                    if e['url'] in seen_urls or not passes_filters(e, include, exclude, since):
                        continue
                    seen_urls.add(e['url'])
                    row = {'url': e['url'], 'lastmod': e.get('lastmod'), 'changefreq': e.get('changefreq'),
                           'priority': e.get('priority'), 'imageCount': e.get('imageCount', 0),
                           'hreflang': e.get('hreflang', []), 'sitemapUrl': sm, 'site': start,
                           'statusCode': None, 'finalUrl': None}
                    batch.append(row)
                    site_count += 1
                for i in range(0, len(batch), CHUNK):
                    if deadline is not None and _clock() >= deadline:
                        stop = timed_out = True  # rows already pushed stay in the dataset
                        break
                    chunk = batch[i:i + CHUNK]
                    if check:
                        sem = asyncio.Semaphore(8)

                        async def one(r, sem=sem):
                            async with sem:
                                r['statusCode'], r['finalUrl'] = await check_status(client, r['url'])
                        await asyncio.gather(*(one(r) for r in chunk))
                    await Actor.push_data(chunk)
                    pushed += len(chunk)
            total += site_count
            Actor.log.info(f'{start}: {site_count} URLs from {len(seen_maps)} sitemap file(s).')
            await Actor.set_status_message(f'{total} URLs so far')
    if timed_out:
        await Actor.set_status_message(f'Stopped before the run timeout: {pushed} URLs kept. Raise the run timeout or lower Max URLs.')
    else:
        await Actor.set_status_message(f'Done: {total} URLs from {len(starts)} site(s).')
