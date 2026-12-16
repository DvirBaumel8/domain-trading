"""Thin RapidAPI relay logic (CR-rapidapi-free-tier-caps 12 Dec 2026). Stdlib only. Code only: not deployed.

Which host runs it (our own server calling the tool code directly, or a proxy in front of the private Apify
actors after Apify's written AUP section 9 approval) is Dvir's decision; this file works for either, because
the tool call is the injected `upstream` function.

One request, in order:
1. X-RapidAPI-Proxy-Secret must equal env RAPIDAPI_PROXY_SECRET (constant-time compare); missing, wrong, or
   no secret configured = 403. Nothing else in the request is read before that.
2. Only then X-RapidAPI-Subscription names the tier (rapidapi_caps.tier_of: unknown or missing = free).
3. The body is JSON (at most 256 KiB). Any client `rapidapiTier` field is replaced with the verified tier.
4. Caps for that tier fail fast (400) before any work; the raw item list is counted as sent.
5. The per-plan breaker (rapidapi_cu_breaker) answers 429 when the plan's day is used up.
6. upstream(tool, input) -> (status, data, seconds), cut at UPSTREAM_TIMEOUT_SECS (under RapidAPI's 180 s gateway,
   so the caller gets our JSON 504, not a gateway hang). Its error text never reaches the caller: a failure is a
   fixed product message. Success returns the item list as is.
Errors use the house shape {"error": {"code", "message", "details"}}.
"""
from __future__ import annotations

import asyncio
import hmac
import json

import rapidapi_caps as caps
import rapidapi_cu_breaker as breaker

SECRET_ENV = 'RAPIDAPI_PROXY_SECRET'
SECRET_HEADER = 'x-rapidapi-proxy-secret'
TIER_HEADER = 'x-rapidapi-subscription'
TOOLS = {
    'rapidapi-bulk-dns-email-auth-checker': 'dns',
    'rapidapi-bulk-domain-availability-checker': 'availability',
    'rapidapi-sitemap-url-extractor': 'sitemap',
}
FAILED = 'The check could not be completed. Please try again later.'
TOO_SLOW = 'The check took too long. Send fewer items.'
UPSTREAM_TIMEOUT_SECS = 170  # RapidAPI's gateway cuts at 180 s with its own non-JSON 504


def error(status: int, code: str, message: str) -> tuple[int, dict]:
    return status, {'error': {'code': code, 'message': message, 'details': {}}}


def _headers(raw) -> dict:
    return {str(k).lower(): v for k, v in (raw or {}).items()}


def verify(headers, environ) -> str | None:
    """The verified tier, or None when the proxy secret is missing or wrong (or none is configured)."""
    h = _headers(headers)
    want = (environ or {}).get(SECRET_ENV) or ''
    got = h.get(SECRET_HEADER)
    if not want or not isinstance(got, str):
        return None
    if not hmac.compare_digest(got.encode('utf-8'), want.encode('utf-8')):
        return None
    return caps.tier_of(h.get(TIER_HEADER))


def _raw_count(inp: dict, key: str) -> int:
    v = inp.get(key)
    if v is None:
        return 0
    if not isinstance(v, list):
        raise caps.CapError(f'{key} must be a list.')
    return len({json.dumps(x, sort_keys=True) for x in v})


def check_caps(kind: str, inp: dict, tier: str) -> None:
    """The actor checks again after normalising; this rejects what is over cap as sent."""
    if kind == 'dns':
        caps.enforce_dns(inp, _raw_count(inp, 'domains'), tier)
    elif kind == 'availability':
        caps.enforce_availability_input(inp, tier)
        n, cap = _raw_count(inp, 'domains'), caps.availability_names_cap(tier)
        if n > cap:
            raise caps.CapError(f'{n} unique names; the limit is {cap}.')
    else:
        caps.enforce_sitemap(inp, _raw_count(inp, 'startUrls'), tier)


async def handle(tool: str, headers, body: bytes, environ, *, upstream, store, now,
                 timeout: float = UPSTREAM_TIMEOUT_SECS) -> tuple[int, object]:
    kind = TOOLS.get(tool)
    if kind is None:
        return error(404, 'not_found', 'Unknown tool.')
    tier = verify(headers, environ)
    if tier is None:
        return error(403, 'forbidden', 'Forbidden.')
    if len(body or b'') > caps.MAX_BODY_BYTES:
        return error(413, 'too_large', 'Request body is over 256 KiB.')
    try:
        inp = json.loads(body or b'{}')
    except (ValueError, UnicodeDecodeError):
        return error(400, 'bad_json', 'The body must be a JSON object.')
    if not isinstance(inp, dict):
        return error(400, 'bad_json', 'The body must be a JSON object.')
    inp.pop(caps.TIER_FIELD, None)
    try:
        check_caps(kind, inp, tier)
    except caps.CapError as e:
        return error(400, 'over_cap', str(e))
    inp[caps.TIER_FIELD] = tier
    if breaker.enabled(environ):
        blocked, _first = await breaker.gate(store, tier, environ, now)
        if blocked:
            return error(429, breaker.CODE, breaker.MESSAGE)
    seconds = 0.0
    try:
        status, data, seconds = await asyncio.wait_for(upstream(tool, inp), timeout)
    except TimeoutError:
        seconds = timeout
        return error(504, 'timeout', TOO_SLOW)
    except Exception:  # noqa: BLE001 - upstream text is never shown
        return error(502, 'upstream_failed', FAILED)
    finally:
        if breaker.enabled(environ):
            await breaker.record(store, tier, breaker.estimate_cu(seconds), environ, now)
    if status in (200, 201) and isinstance(data, list):
        return 200, data
    if status in (408, 504):
        return error(504, 'timeout', TOO_SLOW)
    return error(502, 'upstream_failed', FAILED)
