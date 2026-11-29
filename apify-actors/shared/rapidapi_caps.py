"""Hard input caps for the private RapidAPI proxy actors.

Source of truth. Each private actor ships an identical copy as src/rapidapi_caps.py
(`apify push` only uploads the actor folder); a test keeps the copies byte-for-byte equal.

Timing basis: RapidAPI gateway timeout 180 s = 40 s cold start (unmeasured) + 30 s retry
buffer + 110 s work. Over-cap input is rejected, never clamped: every enforce_* function
raises CapError, and the actor then calls Actor.fail with that message before any network.
Pure functions, no I/O.
"""
from __future__ import annotations

import json

MAX_BODY_BYTES = 256 * 1024

AVAILABILITY_MAX_NAMES = 150
AVAILABILITY_MAX_KEYWORDS = 80
AVAILABILITY_MAX_TLDS = 15
AVAILABILITY_MAX_PREFIXES = 8
AVAILABILITY_MAX_SUFFIXES = 8
AVAILABILITY_MAX_CONCURRENCY = 20

DNS_MAX_DOMAINS = 200
DNS_MAX_SELECTORS = 17
DNS_MAX_CONCURRENCY = 10

SITEMAP_MAX_START_URLS = 3
SITEMAP_MAX_SITEMAPS = 10
SITEMAP_MAX_URLS = 400
SITEMAP_MAX_URLS_CHECKED = 80  # when checkStatus is true


class CapError(ValueError):
    """Input is over a hard cap. The message is shown as the run's failure status."""


def check_body_size(inp) -> None:
    size = len(json.dumps(inp if inp is not None else {}, ensure_ascii=False).encode('utf-8'))
    if size > MAX_BODY_BYTES:
        raise CapError(f'Request body is {size} bytes; the limit is {MAX_BODY_BYTES} bytes (256 KiB).')


def _list_len(inp: dict, key: str) -> int:
    v = inp.get(key)
    if v is None:
        return 0
    if not isinstance(v, list):
        raise CapError(f'{key} must be a list.')
    return len(v)


def _limit_list(inp: dict, key: str, cap: int) -> None:
    n = _list_len(inp, key)
    if n > cap:
        raise CapError(f'{key} has {n} entries; the limit is {cap}.')


def _int_in_range(inp: dict, key: str, default: int, lo: int, hi: int) -> int:
    v = inp.get(key)
    if v is None:
        return default
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        raise CapError(f'{key} must be an integer from {lo} to {hi}.')
    try:
        n = int(v)
    except ValueError:
        raise CapError(f'{key} must be an integer from {lo} to {hi}.') from None
    if n != float(v) or not lo <= n <= hi:
        raise CapError(f'{key} is {v}; allowed {lo} to {hi}.')
    return n


def enforce_availability_input(inp: dict | None) -> int:
    """Input-only checks (body size, list and number limits); no name generation. Returns maxDomains."""
    inp = inp or {}
    check_body_size(inp)
    _limit_list(inp, 'keywords', AVAILABILITY_MAX_KEYWORDS)
    _limit_list(inp, 'tlds', AVAILABILITY_MAX_TLDS)
    _limit_list(inp, 'prefixes', AVAILABILITY_MAX_PREFIXES)
    _limit_list(inp, 'suffixes', AVAILABILITY_MAX_SUFFIXES)
    max_domains = _int_in_range(inp, 'maxDomains', AVAILABILITY_MAX_NAMES, 1, AVAILABILITY_MAX_NAMES)
    _int_in_range(inp, 'concurrency', AVAILABILITY_MAX_CONCURRENCY, 1, AVAILABILITY_MAX_CONCURRENCY)
    return max_domains


def enforce_availability(inp: dict | None, unique_count: int) -> None:
    """unique_count: unique names after combining `domains` with the keyword generator."""
    max_domains = enforce_availability_input(inp)
    if unique_count > AVAILABILITY_MAX_NAMES:
        raise CapError(f'{unique_count} unique names; the limit is {AVAILABILITY_MAX_NAMES}.')
    if unique_count > max_domains:
        raise CapError(f'{unique_count} unique names is over maxDomains ({max_domains}); this actor does not truncate.')


def enforce_dns(inp: dict | None, unique_count: int) -> None:
    """unique_count: unique valid domains after normalisation."""
    inp = inp or {}
    check_body_size(inp)
    _limit_list(inp, 'dkimSelectors', DNS_MAX_SELECTORS)
    max_domains = _int_in_range(inp, 'maxDomains', DNS_MAX_DOMAINS, 1, DNS_MAX_DOMAINS)
    _int_in_range(inp, 'concurrency', DNS_MAX_CONCURRENCY, 1, DNS_MAX_CONCURRENCY)
    if unique_count > DNS_MAX_DOMAINS:
        raise CapError(f'{unique_count} unique domains; the limit is {DNS_MAX_DOMAINS}.')
    if unique_count > max_domains:
        raise CapError(f'{unique_count} unique domains is over maxDomains ({max_domains}); this actor does not truncate.')


def sitemap_url_cap(inp: dict | None) -> int:
    return SITEMAP_MAX_URLS_CHECKED if (inp or {}).get('checkStatus') else SITEMAP_MAX_URLS


def enforce_sitemap(inp: dict | None, start_count: int) -> None:
    """start_count: unique valid start URLs after normalisation."""
    inp = inp or {}
    check_body_size(inp)
    cap = sitemap_url_cap(inp)
    if start_count > SITEMAP_MAX_START_URLS:
        raise CapError(f'{start_count} start URLs; the limit is {SITEMAP_MAX_START_URLS}.')
    _int_in_range(inp, 'maxUrlsPerSite', cap, 1, cap)
    _int_in_range(inp, 'maxSitemaps', SITEMAP_MAX_SITEMAPS, 1, SITEMAP_MAX_SITEMAPS)
