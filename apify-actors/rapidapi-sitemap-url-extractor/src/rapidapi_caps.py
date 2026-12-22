"""Hard input caps for the private RapidAPI proxy actors.

Source of truth. Each private actor ships an identical copy as src/rapidapi_caps.py
(`apify push` only uploads the actor folder); a test keeps the copies byte-for-byte equal.

Timing basis: RapidAPI gateway timeout 180 s = 40 s cold start (unmeasured) + 30 s retry
buffer + 110 s work. Over-cap input is rejected, never clamped: every enforce_* function
raises CapError, and the actor then calls Actor.fail with that message before any network.
Pure functions, no I/O.

Tiers (CR-rapidapi-free-tier-caps 12 Dec 2026): 'free' (RapidAPI BASIC, 50 requests a month, no
overage) and the paid 'pro' / 'ultra' / 'mega'. The free caps are 10 domains or names, and 1 start URL
with at most 10 URLs for the sitemap tool. Tier enforcement is a switch (see tier_from_input,
CR-rapidapi-paid-caps-fix 22 Dec 2026): off (TRUST_ENV unset, as live today, every listing paid-only)
every caller gets the full paid caps; on (TRUST_ENV '1', once a free plan and the verifying relay exist)
the relay's tier field decides, and anything else, or no tier, is 'free' (fail-safe).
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

DNS_MAX_DOMAINS = 100
DNS_MAX_SELECTORS = 17
DNS_MAX_CONCURRENCY = 10

SITEMAP_MAX_START_URLS = 3
SITEMAP_MAX_SITEMAPS = 10
SITEMAP_MAX_URLS = 400
SITEMAP_MAX_URLS_CHECKED = 80  # when checkStatus is true

FREE_MAX_ITEMS = 10
DNS_FREE_MAX_DOMAINS = FREE_MAX_ITEMS
AVAILABILITY_FREE_MAX_NAMES = FREE_MAX_ITEMS
SITEMAP_FREE_MAX_START_URLS = 1
SITEMAP_FREE_MAX_URLS = 10

FREE = 'free'
PAID_TIERS = ('pro', 'ultra', 'mega')
TIER_FIELD = 'rapidapiTier'  # set by the verified relay only; a client value is never trusted on its own
TRUST_ENV = 'RAPIDAPI_TRUST_INPUT_TIER'  # '1' only once the relay is the one path to the actor
UNTIERED = 'pro'  # the tier of every caller while enforcement is off: full paid caps


class CapError(ValueError):
    """Input is over a hard cap. The message is shown as the run's failure status."""


def tier_of(raw) -> str:
    """'pro', 'ultra' or 'mega' when named exactly (any case); everything else is 'free'."""
    t = raw.strip().lower() if isinstance(raw, str) else ''
    return t if t in PAID_TIERS else FREE


def is_paid(tier: str) -> bool:
    return tier in PAID_TIERS


def tier_from_input(inp: dict | None, environ) -> str:
    """The tier for this run. TRUST_ENV '1': the relay's field (missing or unknown = 'free').
    Otherwise tier enforcement is off and every caller gets the full paid caps (UNTIERED)."""
    if (environ or {}).get(TRUST_ENV) != '1':
        return UNTIERED
    return tier_of((inp or {}).get(TIER_FIELD))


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


def availability_names_cap(tier: str = FREE) -> int:
    return AVAILABILITY_MAX_NAMES if is_paid(tier) else AVAILABILITY_FREE_MAX_NAMES


def dns_domains_cap(tier: str = FREE) -> int:
    return DNS_MAX_DOMAINS if is_paid(tier) else DNS_FREE_MAX_DOMAINS


def enforce_availability_input(inp: dict | None, tier: str = FREE) -> int:
    """Input-only checks (body size, list and number limits); no name generation. Returns maxDomains."""
    inp = inp or {}
    cap = availability_names_cap(tier)
    check_body_size(inp)
    _limit_list(inp, 'keywords', AVAILABILITY_MAX_KEYWORDS)
    _limit_list(inp, 'tlds', AVAILABILITY_MAX_TLDS)
    _limit_list(inp, 'prefixes', AVAILABILITY_MAX_PREFIXES)
    _limit_list(inp, 'suffixes', AVAILABILITY_MAX_SUFFIXES)
    max_domains = _int_in_range(inp, 'maxDomains', cap, 1, cap)
    _int_in_range(inp, 'concurrency', AVAILABILITY_MAX_CONCURRENCY, 1, AVAILABILITY_MAX_CONCURRENCY)
    return max_domains


def enforce_availability(inp: dict | None, unique_count: int, tier: str = FREE) -> None:
    """unique_count: unique names after combining `domains` with the keyword generator."""
    max_domains = enforce_availability_input(inp, tier)
    cap = availability_names_cap(tier)
    if unique_count > cap:
        raise CapError(f'{unique_count} unique names; the limit is {cap}.')
    if unique_count > max_domains:
        raise CapError(f'{unique_count} unique names is over maxDomains ({max_domains}); this actor does not truncate.')


def enforce_dns(inp: dict | None, unique_count: int, tier: str = FREE) -> None:
    """unique_count: unique valid domains after normalisation."""
    inp = inp or {}
    cap = dns_domains_cap(tier)
    check_body_size(inp)
    _limit_list(inp, 'dkimSelectors', DNS_MAX_SELECTORS)
    max_domains = _int_in_range(inp, 'maxDomains', cap, 1, cap)
    _int_in_range(inp, 'concurrency', DNS_MAX_CONCURRENCY, 1, DNS_MAX_CONCURRENCY)
    if unique_count > cap:
        raise CapError(f'{unique_count} unique domains; the limit is {cap}.')
    if unique_count > max_domains:
        raise CapError(f'{unique_count} unique domains is over maxDomains ({max_domains}); this actor does not truncate.')


def sitemap_url_cap(inp: dict | None, tier: str = FREE) -> int:
    """Per site and in total. Also the default for an omitted maxUrlsPerSite (10 on free, never 400)."""
    if not is_paid(tier):
        return SITEMAP_FREE_MAX_URLS
    return SITEMAP_MAX_URLS_CHECKED if (inp or {}).get('checkStatus') else SITEMAP_MAX_URLS


def sitemap_start_cap(tier: str = FREE) -> int:
    return SITEMAP_MAX_START_URLS if is_paid(tier) else SITEMAP_FREE_MAX_START_URLS


def enforce_sitemap(inp: dict | None, start_count: int, tier: str = FREE) -> None:
    """start_count: unique valid start URLs after normalisation."""
    inp = inp or {}
    check_body_size(inp)
    cap = sitemap_url_cap(inp, tier)
    starts = sitemap_start_cap(tier)
    if start_count > starts:
        raise CapError(f'{start_count} start URLs; the limit is {starts}.')
    _int_in_range(inp, 'maxUrlsPerSite', cap, 1, cap)
    _int_in_range(inp, 'maxSitemaps', SITEMAP_MAX_SITEMAPS, 1, SITEMAP_MAX_SITEMAPS)
